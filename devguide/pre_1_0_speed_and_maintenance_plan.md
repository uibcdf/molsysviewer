# Speed and maintainability before MolSysViewer 1.0

**2027-01-01. Speed and maintenance review in progress.** MolSysViewer owns
the measurements and fixes. The principal maintainer decides which
limitations are acceptable for the supported profile. Use the
[G5 evidence](pre_1_0_consolidation_plan.md#development-checks-g5) and
[agreed scope](pre_1_0_consolidation_plan.md#supported-scope-for-review)
to establish how fast the scientific workflows are, then review what
it costs to change them safely. Keep the original 31 consolidation tasks
and the earlier [collection plan](view_and_viewer_implementation.md#current-handoff)
separate. These two steps precede the human walkthrough and editorial review.

| Step | Starts from | Finish with | State |
| --- | --- | --- | --- |
| 1. [Speed](#1-speed-across-workflows) | Clean G5 revision, checked runtime, proposed scope and named comparison inputs | Results by operation and host, fixes with matched measurements and an explicit disposition for every miss | C5 replayed. [P1](performance/startup_20261228.md) and [P2](performance/startup_20261228.md#ordered-atom-identity) in progress |
| 2. [Maintenance](#2-maintenance-risk) | Step 1 output, including any optimizations and remaining experimental paths | Reviewed ownership and risk register, targeted simplifications, preserved scientific contracts and repeated timings for affected workflows | [Scoped review in progress](performance/transfer_ownership_20261231.md#maintenance-decisions). Final decision follows step 1 |

Record the revision, input, result, counterexample or missing evidence,
owner and next action for every row below. Keep long receipts with
[shared development data](development_data.md#verify-inputs-from-a-clone).
Link the results here and update the [checkpoint](checkpoints.md#resume-in-one-page)
when each step finishes. Reuse unchanged evidence with its original scope.
An open regression, an unmeasured required path or an unreviewed exception
keeps the relevant step open. Interrupt for blocking consumer reports.

## 1. Speed across workflows

Start with the [current decisions](performance/speed_decisions_20270101.md#decisions-to-review-before-10)
and the [verified inputs](development_data.md#january-1-speed-and-maintenance).
The new HP35 results cover Python opening and selection. The notebook
checks cover moving capture, 30 full-trajectory recoveries and independent
windows. Keep GPU and installed evidence separate. Before deciding on a
cold tab exception, repeat #442 on the dedicated display. The
[January 1 activation study](performance/tab_activation_20270101.md)
measured load, clipping and pocket geometry together. Keep the 1 s
target open and check the interval from activation through retirement
alongside the next physical GPU comparison. Use the
[display checklist](performance/display_checks_20270101.md) for the
device, browser, process and window checks.
The [HP35 ANGLE diagnostic](performance/hp35_angle_20270101.md)
measured the first draw and pick on the disconnected RTX. Keep
this route distinct from C1. Review discovery and first use with
[PharmacophoreMT #227](https://git.uibcdf.org/MolI/pharmacophoremt/issues/227).
The [first scientific use study](performance/first_scientific_use_20270101.md)
measured the cumulative cost through a benzene evaluation and a
separate first MolSysMT query. The integrated factory moves work
to the first tools request. The [integrated repeat](performance/integrated_first_use_20270102.md)
confirmed the same scientific results across the development wheel
and source. Track the first form lookup in
[MolSysMT #833](https://git.uibcdf.org/MolI/molsysmt/issues/833).
Repeat with the actual producer pair before changing the startup decision.
The [January 2 repeat](performance/startup_palettes_20270102.md)
keeps one batch per built-in palette and records mixed results for
deferred registration. The first form lookup and atom-name query
together took 282 → 7 ms with MolSysMT #833 on 181L.
The [discovery repeat](performance/media_discovery_20270102.md)
measured 1.54–1.56 s across the three automatic workflows.
Use cumulative time through the first evaluation when reviewing
provider changes. Keep the media backend guards in the maintenance review.
The [TopoMT experiment](performance/topomt_discovery_20270102.md)
keeps the discovery order and separates selection from the first
pocket draw. The change is available for provider review.
The [PharmacophoreMT comparison](performance/pharmacophore_discovery_20270102.md)
shows a faster first selection in both import orders. Review the
first workspace access and draw together before adopting the patch.

The [December 28 study](performance/startup_20261228.md) covers the
message preflight and P1 in Python, JupyterLab and Qt with software
rendering. The dedicated display was disconnected. Repeat on Ixtlilton
with the display attached, checking the actual process and PCI device
before comparing times. Agree on latency and memory targets with the
principal maintainer. MolSysViewer owns the repeat and the subsequent
comparison. The [P2 reconstruction comparison](performance/startup_20261228.md#ordered-atom-identity)
preserved both identity checks and reduced median Python recovery time
by 12.2% and 18.7% with [MolSysMT PR #811](https://git.uibcdf.org/MolI/molsysmt/pulls/811).
The [P2 lifetime study](performance/opening_lifetime_20261228.md) covers
cancellation, replacement and retry in IPython and compares binary delivery
with JSON fallback at the Python sender. Both retention defects are fixed.
The [December 29 comparison](performance/hp35_sender_20261229.md)
covers the integrated H5MSM reader and Movie, then fixes the provider
revision to compare Python senders. Include the last acknowledgement
and temporary list storage in the live repeat. Measure first draw,
first molecular hit and the visible response to interruption while
checking for late work on both routes. The [projection repeat](performance/hp35_sender_20261229.md#receiving-the-faster-projections)
measured a 52.4% reduction for the larger binary sender with MolSysMT
`9c862563`. Use the same provider on both sides of the next comparison.

The [P6 cold tab profile](performance/cold_tabs_20261229.md) separates
creation, native load, draw, activation and teardown on software.
Pausing until the collection requests a draw blocked an earlier Movie
draw request in the probe. Keep the current behaviour. The
[Vulkan repeat](performance/vulkan_tabs_20261229.md) covered the
window exercises and 90 cold switches. The three p95 values were
1.51–1.60 s. The [section experiment](performance/selection_section_20261229.md#the-cold-section)
reduced the handler time with no consistent gain in switch p95.
The [December 30 study](performance/cold_tab_work_20261230.md)
measured 180 switches. The three primary series reached the verified
draw at 1.17–1.22 s at p95. The complete check took 1.55–1.81 s.
The [native program study](performance/cold_tab_programs_20261230.md)
followed the initial commit and component update. The pilot
deferred two optional shader variants. It saved 19–51 ms at the
median through the verified draw with mixed p95 results. Keep the
current runtime for P7 and P8. In [180 further switches](performance/navigation_recovery_20261231.md#p6-pausing-the-incoming-tab)
pausing the incoming canvas brought the draw forward, but the full
p95 stayed above one second. The trial remains outside the product.
First-use costs and physical presentation remain pending.

The [P7 session and project study](performance/session_project_20261230.md)
separates warm Python recovery from the first read and the
JupyterLab cell through verified capture. Both live formats
restored the selected lining and the subsequent benzene selection.
The [P7 standalone HTML study](performance/standalone_html_20261230.md)
verified the same scene offline and preserved the existing page
after an interrupted write. The [P7 PNG study](performance/marked_png_20261230.md)
fixed the first marked export and measured two resolutions.
The [P7 panel study](performance/publication_panels_20261230.md)
verified the paired print and replay on two rendering paths.
The [P7 vector study](performance/publication_vectors_20261230.md)
verified both TcTIM layouts and measured bounded SVG reuse.
The [December 31 study](performance/movie_recovery_20261231.md)
records native Movie, structural Cycles on CPU and the 30-cycle
JupyterLab recovery trial. The same study covers the P4 keyboard
and freeze fixes, the M1 history replay, ownership paths and three M4
rehearsals. The [navigation and recovery study](performance/navigation_recovery_20261231.md)
verified the spatial query inside JupyterLab, fixed a rapid return
to the same frame and compared 60 MSVP cycles with three controls.
The [transfer and Studio study](performance/transfer_ownership_20261231.md)
verified HP35 on Vulkan, cancellation, replacement, JSON fallback,
the camera restore, Studio refreshes and weak ownership across 30 cycles.
It includes the M1 update, M2 and M3 ownership and cache decisions and
the M5 fix for [#440](archive/binary_transfer_ownership.md).
The [replacement study](performance/replacement_20261231.md) records the
P2 sender correction for [#441](archive/python_transfer_replacement.md),
P3 paced camera draws, P6 cold program queries and P8 surviving comm
paths in both molecular and nested outputs. Three M4 challenges caught
the loss of endpoint ownership, scene order and failed chunk isolation.
The [P3, P6 and P8 follow-up](performance/tab_recovery_20261231.md)
closed [#443](archive/collection_draw_context.md) and checked 90
completed switches and 276 changed poses. Five additional starts
lost the active context when the browser GPU process changed.
The compositor experiment did not prevent that loss. Keep the
current depth passes and the three launch results separate.
Continue with the small [#442](pending_bugs/vulkan_collection_activation.md)
control on the connected display, the cold activation target, physical
C1 and visible presentation.
Recheck #396 after upstream changes. Review the affected paths and
remaining risks after deciding the speed exceptions.

The [P3 181L profile](performance/interaction_181l_20261229.md)
checks picks and camera moves on software with Studio closed.
The [Studio study](performance/studio_181l_20261229.md) checks the
hierarchy and region selections with the panel open, then adds
contacts, a surface, a label, scalar colours and comparison. The
[loaded canvas study](performance/canvas_181l_20261229.md) repeats
the four gestures with those layers and traces Studio drag events.
On the dedicated display follow event delivery through presentation
during sustained motion. MolSysViewer owns the dropped-frame
measurements and pixel checks.

The [P4 study](performance/trajectory_20261229.md) covers Movie
seeks, preview and pause, the linked plot, comparison and dynamic
region membership, eviction and JSON transport. The collection
activation fix restores the initial region request. On the
[follow-up](performance/navigation_recovery_20261231.md#p4-default-budget)
the default 25 ms budget held in all three MolSysMT `e94d746fe`
kernels and the repeat on `c8b9d592`. Verify sustained scrubbing and
the two intermediate Movie states on the physical display. Headless
Vulkan drew both in three runs. Keep the 1000 ms test budget explicit.

The [P5 study](performance/scientific_20261229.md) separates
calculation, publication, drawing, selection, history and a
single-frame edit. It records a 34.4% median reduction in the
literal-colour case. The [P5 follow-up](performance/wide_queries_20261229.md)
records the wide query improvement in MolSysMT and the OpenCASTp
result, subscriptions, selection and cancellation with a held
worker. The [selection follow-up](performance/selection_section_20261229.md#selection-during-opencastp-work)
reversed the order and measured warm capture and active calculation.
The [first marked draw study](archive/first_selection_vulkan_context_loss.md)
separates selection, renderer and reply timing. The software delay
precedes the draw. The [one-atom probe](archive/first_selection_vulkan_context_loss.md#minimal-reproduction)
isolated the mask draw in the unmodified native renderer.
[The #433 correction](archive/first_selection_vulkan_context_loss.md#resolution)
preserves the context and both capture replies on headless Vulkan.
[Six cold and warm runs](performance/transfer_ownership_20261231.md#first-selection)
preserved all marked draws. Keep the first-use path free of a mandatory
warm-up. Measure sustained input separately.
For fresh measurements [verify the unit provider](units_and_quantities.md#checking-the-unit-provider)
before and after loading a structure. Keep earlier inputs separate.
Keep event delivery and frame scheduling separate from native work.

**Start with the default experience.** Record the time from a user action
to a correct, usable result. Break it down into Python work, transport,
native application, draw, presentation and I/O where applicable. Record
first use and reuse separately. The scientist waiting to select an atom
experiences all of these costs.

### Work and evidence

Use the existing [benchmark drivers](../devtools/benchmarks) and the
[rendering scenes](pre_1_0_rendering_work_plan.md#benchmark-scenes).
The rows are measurement assignments. Extend the nearest driver when it
cannot observe the requested outcome. Identify the missing observation
before drawing a conclusion.

| ID | Exercise | Measure and verify |
| --- | --- | --- |
| P1 | Fresh Python import, empty `View`, `show()`, first file and reuse. Start with dialanine and 181L. | Use `startup_baseline.py` for Python preparation only. Check cold and warm widget and Qt startup separately, through first usable pick. Include conversion, bytes, serialization, decoding, upload and memory. Verify atom identities and coordinates. |
| P2 | Load HP35 at 104,856 and 314,568 atoms. Cancel, supersede and retry. Compare binary and fallback paths. | Replay the [C1 launch recipe](performance/opening_baseline_20261226.md#reproduce-the-series), then profile session reconstruction and native creation. Time first draw, first hit, cancellation acknowledgement and resource release. Keep the previous scene usable on failure. Increase stress size only within measured limits. |
| P3 | Orbit, zoom, pick atoms and residues, select a region and open the System hierarchy. Repeat with overlays, contacts, labels, surfaces, scalar colours and comparison. | Measure input to visible response, long pauses, dropped frames and frame intervals. Validate picked indices, colours, missing values, clipping, camera and pixel quality. Include both a collapsed and a populated Studio panel. |
| P4 | Play, seek forward and backward, scrub a trajectory, synchronize comparison and plots, update dynamic regions and stop Movie. | Separate requests, application and displayed frames. Exercise cache hits, misses and eviction. Count late frames, verify original frame indices, times, contacts and measurements. Use `trajectory_transport_baseline.py` and `trajectory_orbit.py`. |
| P5 | Perform a scientific edit, selection expansion, contact query, add-on result and Undo/Redo. Try a slow or cancelled provider. | Time calculation separately from publishing and drawing. Measure responsiveness while busy, invalidation cost, history memory and subscriptions. Use `interactions_detector.py`, `interactions_residency.py` and `scene_history_memory.py`. Check revisions, provenance and rejection of obsolete results. |
| P6 | Switch tabs, dock, open and close independent and pinned windows, follow the active view, redisplay and recover. | Use [mixed notebook and tab controls](view_and_viewer_implementation.md#mixed-notebook-and-tab-budgets), `endpoint_isolation.py` and `qt_transport_baseline.py`. Separate cold switches and resident redraws. Attribute each draw to its view and endpoint. Track WebGL contexts and outstanding callbacks. |
| P7 | Save and reopen MSV and MSVP, publish HTML, open it offline and export PNG, panels, vector figures and video. Include optional Blender preparation, Cycles stills and Movie when enabled. | Time snapshot, write, reopen, first useful interaction, first frame, encoding, sustained throughput and cancellation. Compare cameras, pixels, units, labels, frame order and decoded output. Isolate render device, samples and resolution. Confirm failed saves preserve earlier work. |
| P8 | Repeat open, capture, switch, close and recover for 30 cycles in each applicable host. | Record process-tree RSS, collected heap, VRAM when measurable, native allocations, retained view IDs, workers and pending jobs across cycles. Require correct frames and disposal. Separate application retention from [JupyterLab retention, #396](https://git.uibcdf.org/MolI/molsysviewer/issues/396) and [Mol* retention, #37](https://git.uibcdf.org/MolI/molsysviewer/issues/37) observations. |

Cover headless Python, live JupyterLab, local Qt on the physical display,
standalone HTML and supported embedded clients where the operation exists.
Mark inapplicable cells with a reason. Give optional features and the
[remote preview](https://git.uibcdf.org/MolI/molsysviewer/issues/22)
separate results. Keep [moving captures](https://git.uibcdf.org/MolI/molsysviewer/issues/35)
and [recovery](https://git.uibcdf.org/MolI/molsysviewer/issues/36)
traceable to their own observations. Human visual acceptance stays separate.

For P3 and P6, [two exported page and popup checks](performance/interaction_181l_20261229.md#tracking-the-trajectory-warning)
traced all four Mutative warnings to Mol* `UpdateTrajectory` on two
manual steps. Both surfaces stayed synchronized. Keep the current
action. Measure ordinary frame stepping against a budget before
considering an alternative. The listener can affect the cost of logging.

### How to start and judge a result

On Ixtlilton first run the [C5 offline replay](performance/opening_decision_20261226.md#replay-on-ixtlilton)
including the pinned manifest checks. From a clean checkout with the JS
dependencies installed, check the probes in `MolI_dev@3.14`.

```bash
git status --short --branch
git rev-parse HEAD
python -B -m pytest --receptor=llm tests/test_opening_comparison.py
python -B -m devtools.benchmarks.startup_baseline --case dialanine --repeats 3
(cd molsysviewer/js && npm run test:perf)
```

These are preflights. The [startup driver](../devtools/benchmarks/startup_baseline.py)
suppresses sends. Its Python subtotal excludes the MolSysViewer import,
explicit widget setup and display. The message driver pauses the canvas and measures
five samples per operation and panel state. A duration rounded to zero
is below timer resolution. Neither observation measures a displayed frame.

1. Freeze revisions, runtime identity, actual inner imports, fixture
   hashes, renderer, driver, machine, power profile, viewport, drawing
   buffer, camera, quality, caches and repetitions. Use the
   [receiving rules](engineering_rules.md#receiving-provenance-and-diagnostic-attribution).
   Compare identical inputs on the same host. Keep physical GPU,
   SwiftShader, CPU and optional accelerated rendering results separate.
2. Collect at least three independent launches per side, alternating order.
   Report every cold trial and the median. For interaction record at least
   100 steady-state samples per launch and the nearest-rank p95 per launch.
   Keep the established 30-switch and 30-reopen series separate. Preserve
   timeouts, cancellations, raw samples, peaks, retained resources and
   failures. Record timer resolution and avoid inferring display times
   from acknowledgements.
3. Reject a speedup that loses scientific identity, fidelity or work,
   exceeds a hard resource limit, leaves a wrong frame, owner or job, or
   swaps for a cheaper representation. Stop at the applicable
   [resource bounds](view_and_viewer_implementation.md#collection-baseline-and-budgets).
   Investigate sustained growth immediately. For a repeatable cost increase
   above 10% outside normal variation, confirm with a second matched run
   and profile the stage before accepting a baseline. Track tail latency
   independently even if the median improves.
4. For operations without an absolute target, measure G5 first, compare
   with the last compatible evidence and agree a per-workflow latency
   and memory budget **before** optimizing. Record the slowest step, test
   one change at a time and keep a working fallback. Decide whether to
   adopt, revise or revert from repeated paired results. A first measurement
   alone leaves the performance assessment open.

### Starting targets and outstanding measurements

| Workload | Engineering objective | Comparison |
| --- | --- | --- |
| HP35 first draw | Reduce each C1 median by at least 30% | C1 15.32 / 30.19 s, targets about 10.72 / 21.13 s. Keep the original 1440 × 1100 viewport and 1008 × 480 buffer. Verify first pick separately. |
| 181L tab return | Cold p95 below 1 s over 30 switches | All six historical series missed at 1.55–1.87 s, despite meeting existing limits. Repeat the 1920 × 1080 control. |
| Navigation on the physical GPU at 1920 × 1080, DPR 1 | 181L and TcTIM orbit p95 ≤ 16.7 ms, pick to visible highlight p95 ≤ 50 ms. HP35 at 104,856 atoms p95 ≤ 33.3 ms, cached change to draw p95 ≤ 100 ms | Record actual presentation and dropped frames alongside application draws. |
| Message handling at 95,000 atoms | Median unknown message < 5 ms, actual region hide < 20 ms in both panel states | Use the [corrected benchmark](archive/message_benchmark_hierarchy.md) and check the independent dynamic frame request budget. |
| Optional warm Blender preview | 181L first 640 × 360 draft after settling ≤ 1 s at p95, navigation p95 within 10% of baseline | Compare only with the same device and profile. Track final-quality offline throughput separately. |

On December 28 the three verified C5 manifests reproduced the historical
decision. The [typed experiment](performance/opening_decision_20261226.md)
gave 13.96 / 23.81 s and raised peak process-tree memory. Keep both
experimental switches off. With session read and Python delivery now
measured, profile controller construction and staged tab redraws.
The [rendering objectives](pre_1_0_rendering_work_plan.md#speed-and-visual-quality)
and the larger [#15](https://git.uibcdf.org/MolI/molsysviewer/issues/15)
and [#16](https://git.uibcdf.org/MolI/molsysviewer/issues/16) proposals
retain their scope. For a missed goal, record the actual cost, affected
users, best safe alternative, owner and review decision. Keep the miss
visible even when a limitation is accepted.

## 2. Maintenance risk

The [January review](performance/speed_decisions_20270101.md#ownership-and-maintenance)
recalculates churn after moving panel admission and delivery into one
owner. Keep the close regression for derived atom indices. Continue
with the same ownership checks after any changes from physical C1.

The [collection ownership review](performance/ownership_review_20270101.md)
checks these paths with reversed atom order, an independent reference,
both window modes and a negative selection control. Repeat after any
changes to the controller or its scientific projections.

**First assignment.** Follow a Studio panel switch from the real handle
to the browser controller, Python owner, projected state and teardown.
Then trace a right-hand comparison pick back to the selected source
atoms. Use the [architecture](architecture.md), [runtime routing](runtime_message_router.md)
and [scene contracts](scene_contracts.md) to check each transition.
Write down where a change must be made, why and which test would detect
a missing update. Recheck the same paths after simplification.

| ID | Review | Evidence required |
| --- | --- | --- |
| M1 | Compare the pre-consolidation source, G5 and the end of step 1. Rank frequently edited modules by size, churn, concurrent edits and weakly exercised branches. | Use the [replay below](#reproduce-the-change-history). Inspect the largest diffs and longest decision paths. Separate bulk moves, tests and generated files. Explain each high-risk change with an actual scenario. |
| M2 | Draw the ownership and dependency paths for `View`, `Viewer`, the controller, transport, Studio, session/project state and add-ons. | Identify the authoritative writer, projections, invalidation, error rollback, cancellation and disposal for each stateful path. Review new import cycles, duplicated scientific rules and conditionals spread across the Python/TypeScript boundary. Apply the [core and add-on boundary](core_and_addon_boundary.md). |
| M3 | Inspect public API growth, commands, schemas and experimental flags. Audit each cache and fast path added for speed. | Check public inventory and contract diffs, argument digestion, provider discovery, defaults, old formats, fallback and eviction. For each extra path record its measured benefit, owner, lifetime, fallback test and retirement condition. Remove obsolete internal branches only after checking consumers. |
| M4 | Rehearse three small changes in disposable work. Trace a new panel action, a persisted scientific field and a late result after a tab switch. | Record files and layers touched, duplicated decisions, time to locate the owner and the smallest useful tests. Omit one required mapping, invalidation or cleanup deliberately and demonstrate a failing test. Restore the correct path and verify it. Keep temporary mutations out of the product. |
| M5 | Fix high-risk cases individually and repeat the evidence. | Put a failing guard around the behaviour first. Prefer removing duplication or moving a coherent responsibility to its existing owner. Preserve the simple `View` path, collection isolation, scripts, add-ons and recovery. Repeat affected Python, browser and host checks, the step 1 timings and memory observations. |

A **high risk** has a concrete failure path, for example two competing
writers, a stale scientific mapping that can be accepted, an unbounded
owner lifetime, an incompatible public change or silent corruption that
escapes the guards. Fix it or revert the introducing change before moving
on. For a plausible but unconfirmed risk, reproduce it or bound it with a
test. For lower-impact debt record the owning issue, impact and trigger
for reconsideration. Length and co-edits select places to inspect.
Splitting a file is useful only when the change becomes easier to reason
about and verify.

### First measurements for prioritization

From `0dd6fac9` through `6512b6c1` product source grew from 124,721 to
131,011 physical lines (+5.04%). Both revisions have 24 files over 1,000
lines and five over 2,000. The public callable inventory grew from 807 to
817 and the contract gained 14 declarations with all 1,042 previous ones
unchanged. The [earlier inventory](pre_1_0_consolidation_plan.md#scope-and-maintenance-before-g5)
describes the different scopes.

Of 43 first-parent commits, 24 changed product source across 147 files.
[Python View](../molsysviewer/viewer/core.py) and the
[TypeScript controller](../molsysviewer/js/src/managers/viewer-controller.ts)
changed in 11 each, four together. Browser message definitions and Studio
panel types changed together six times. Fourteen of the 24 commits touch
more than ten source files. Among the ten smaller edits the most common
pairs occur only twice. Examine the actual wiring before attributing
coupling to the architecture.

On `82b3da7e` the JS unit tests covered 2,140 of 5,380 controller lines
(39.77%). The panel-switch and reference-pick paths deserve a cross-check
against [group-panel-interaction](../molsysviewer/js/tests/e2e/group-panel-interaction.e2e.ts)
and [trajectory-comparison](../molsysviewer/js/tests/e2e/trajectory-comparison.e2e.ts).
Count browser assertions and observed failures separately from unit
coverage. The [G5 results](pre_1_0_consolidation_plan.md#development-checks-g5)
identify which checks ran. Recalculate after the speed work.

### Reproduce the change history

Run from the repository root in `MolI_dev@3.14`. Use the two recorded
commits first. Repeat with the clean G5 and speed revisions as endpoints.
Count physical lines including comments and blank lines. Churn sums
insertions and deletions against the first parent. A rename counts as
removal and addition. The ten-file cut is a sensitivity check.

```python
from collections import Counter
from itertools import combinations
from subprocess import check_output

def git(*args):
    return check_output(["git", *args], text=True).splitlines()

base, end = "0dd6fac9", "6512b6c1"
product = [":(glob)molsysviewer/**/*.py", ":(exclude,glob)molsysviewer/js/**/*.py",
           ":(glob)molsysviewer/js/src/**/*.ts", ":(glob)molsysviewer/js/src/**/*.tsx"]
for rev in (base, end):
    lines = [int(row.rsplit(":", 1)[1]) for row in git("grep", "-c", "^", rev, "--", *product)]
    print(rev, sum(lines), sum(n > 1000 for n in lines), sum(n > 2000 for n in lines))

touch, churn, pairs, small, sizes = (Counter() for _ in range(5))
for rev in git("rev-list", "--first-parent", f"{base}..{end}"):
    files = []
    for row in git("diff", "--no-renames", "--numstat", rev+"^1", rev, "--", *product):
        added, removed, path = row.split("\t")
        files.append(path)
        churn[path] += int(added) + int(removed)
    sizes[len(files)] += 1
    touch.update(files)
    pairs.update(combinations(sorted(files), 2))
    if len(files) <= 10:
        small.update(combinations(sorted(files), 2))
print(sizes, len(touch))
for counts in (touch, churn, pairs, small):
    print(counts.most_common(4))
print(pairs[('molsysviewer/js/src/managers/viewer-controller.ts', 'molsysviewer/viewer/core.py')])
```

## Return to the 1.0 plan

Publish a short decision for each step with the reviewed scope, costs,
residual risks, regression guards and supporting evidence. Reopen affected
G5 checks if fixes change their inputs. Then resume the
[human walkthrough](pre_1_0_human_review.md), including 7.2 and the
visible Qt/GPU session. Follow the [documentation handoff](path_to_1_0.md#documentation-review-handoff)
with MolSysMT **Tools → Basic → Convert** first, then MolSysViewer.
The final producer pair and installed qualification require the later
joint decision. Neither step selects release versions.
