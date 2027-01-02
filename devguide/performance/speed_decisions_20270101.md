# HP35, Studio ownership and Jupyter recovery

**January 1, 2027. Development checks passed. Physical display and speed
decisions remain open.** Use the [shared evidence](../development_data.md#january-1-speed-and-maintenance)
with the [speed and maintenance plan](../pre_1_0_speed_and_maintenance_plan.md).
The product revision is `d019f7ae`. The revised Jupyter check is
`9d03d56f`. MolSysMT `9c862563` stayed fixed. These are source checks
on Linux with Python 3.14.10, outside the installed release process.

## Opening and first selection

We alternated fresh processes from `70d4aaf5` and the new tree on the
same two HP35 MSV files. Each time is a median in ms over three processes per side
unless marked as a repeat. Opening ends when synchronous `load_session`
returns with Movie restored. Selection starts after building the binary
packet. It calls `view.active_selection.set([482, 333, 12])`, including
the history checkpoint. A subsequent call sets `[1]`. Neither measure
includes drawing or pointer delivery.

| Atoms | Opening | Packet | First selection | Next selection | Peak RSS through opening, MiB |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 104,856 | 6,233 → 6,426 | 347 → 348 | 201 → 170 | 10.2 → 10.1 | 479 → 471 |
| 104,856, five pairs repeated | 6,056 → 5,909 | 351 → 351 | 201 → 169 | 10.2 → 10.3 | 479 → 471 |
| 314,568 | 9,870 → 9,431 | 1,091 → 1,065 | 619 → 489 | 17.3 → 17.8 | 721 → 704 |

The smaller opening changed direction on repeat. Keep it inconclusive.
At 314,568 atoms the new three openings took 9.34–9.62 s against
9.78–9.88 s. The 4.4% reduction is a local observation. The first
selection fell 16% and 21%. Keep the cheap subsequent path. Do not
infer a visible highlight or the C1 target from Python timings.

The [state reader](../../molsysviewer/viewer/state.py) hashes ordered
rows in batches of 1,024. Both the embedded Movie system and the
converted candidate are still independently checked. The encoder
receives strings and nulls. The [tests](../../tests/test_state_structure_identity.py)
compare against complete JSON encodings including Unicode, escapes,
empty input and exact batch boundaries for both schemas. The
[source binding](../../molsysviewer/loaders/_source_records.py) uses
contiguous slices or bounded strided reads. Signed zeros are normalized
on a detached copy. The MolSys setter copied Fortran input to C order,
so [the unit check](../../tests/test_source_records.py) tests the hash
function directly with C, Fortran, reversed and big-endian arrays.

All trials preserved the original selection `[5, 15]`, saved frame,
ordered identity, binding, metadata, arrays and selected atom records.
The independent coordinate comparison checked all ten structures at
0.00002 Å absolute tolerance. The [Recorda control](../recorda_provenance.md)
also verified the effective source axes, persisted distance, empty-result
rejection and explicit provider record. MolSysMT records the query.
MolSysViewer still owns the persistence decision. Recording remains optional. The temporary journals were discarded.

## Ownership and maintenance

The four-field atom index still marks duplicates ambiguous. It removes
all 81 combinations of missing fields once per index. An existing
reference to a closed view previously kept the index alive. The new
[close action](../../molsysviewer/viewer/core.py) releases the derived
tables after callbacks without discarding the molecular system. A real
dialanine regression failed before the fix. For HP35 the dict, list and
tuple headers alone occupy 13.9 and 36.5 MiB. The release assertion
checks object ownership. RSS also includes the allocator and unrelated
arrays. At the second selection, peak RSS was still about 525 and
821 MiB on both sides.

| Path | Decision and guard |
| --- | --- |
| Source and atom caches | One system per view. Retain until an announced edit, replacement or close. Keep only while repeat lookups justify the memory. Recheck [identity rejection and replacement](../../tests/test_loading_identity_prevalidation.py) after changing projections. |
| Binary topology and reuse | Both switches remain off. [Cache checks](../../tests/test_topology_cache.py) cover bounds, eviction, late supersession, fallback and edits. The [existing inventory](transfer_ownership_20261231.md#maintenance-decisions) covers unchanged caches. Reassess on physical C1. |
| Panel ownership | [Widget routing](../../molsysviewer/js/src/messages/popup-channel.ts) assigns the sending window independently of the followed canvas. [One Python owner](../../molsysviewer/viewer/_panel_lifecycle.py) now resolves both pending readers and ordinary delivery by live endpoint, add-on, panel, view and mount. Legacy actions without a mount retain their contract. [Tests](../../tests/test_addon_read_only_actions.py) reject stale mounts and cross-window actions in both edit states. |
| Draw and disposal | Pin and follow passed all four combinations, including a disabled provider and retry. Redisplay, transfer, three injected losses, removal of rejected canvases and a single playback clock passed in [Jupyter](../../tests/test_viewer_collection.py). Keep the existing native depth and program paths until measured in a complete scene. |

Counting product lines by the [same method](../pre_1_0_speed_and_maintenance_plan.md#reproduce-the-change-history)
gave 124,721 before consolidation, 131,011 at G5, 131,335 at `70d4aaf5`
and 131,386 now. The counts above 1,000 and 2,000 stayed at 24 and five.
Since G5, 22 of 75 first-parent commits changed 23 product files.
Python core leads churn at 449 lines across seven commits, including
moves. Core shrank from 4,848 to 4,782 lines in this batch. The panel
owner grew from 240 to 315. The controller remains at 5,419 lines.
Core and lazy projection changed together three times. Keep panel
policy out of both the general event loop and the controller. Recheck
those boundaries when modifying a transport or a projection.

## Capture and frame recovery

[Forgejo #35](../pending_bugs/jupyter_moving_popup_capture_deadline.md)
has a new, separate failure mode in the test. On `d47f174e` all eight
moving saves completed before cancellation left one scheduled callback
on the widget. A fresh observer identified `Viewer._refresh_indicators`.
The save registry and capture registry were empty and the path absent.
The [guard](../../tests/_jupyter_live_capture.mjs) now requires those
facts immediately. Only the project's actual indicator handle can still
be scheduled. It must drain within two seconds after the verdict.
The negative control detected a separate callback immediately. No request
timeout or save policy changed.

The complete rerun took 149.06 s. Six stopped round trips, four Studio
checks and eight moving saves passed. Two used the five-second public
default. Six delayed cases each held two real queries with the original
ten-second budget. Cancellation and timeout left no file, pending
request or timer. The independent historical popup startup failure
remains unexplained.

For [#36](../pending_bugs/recovered_canvas_initial_structure_observation.md)
the original view remained open in one kernel per run. We pressed
**Next** in its popup at index zero and held the outbound command in
every other cycle. While held, only the popup reached one. Delivery
produced one Python callback, one revision increment and one absolute
projection to each renderer. Python remained at one before saving.
A different view reopened at one with all coordinates checked each time.

| Source and loaded structures | Cycles | Reopened views alive after collection | Extra registered widgets or popups | Kernel RSS, first → last MiB | Collected JS heap, first → last MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| `70d4aaf5`, 0, 8, 3 | 30 | 0 | 0 | 397.8 → 398.8 | 79.9 → 83.0 |
| `d019f7ae`, all 5,000 starting at 4,999 | 30 | 0 | 0 | 420.8 → 413.9 | 85.1 → 88.2 |

The inputs differ. Compare each run to itself. The harness removed
its references to closed windows before browser collection. The heap
increase alone cannot identify retained objects. Keep
[Forgejo #396](https://git.uibcdf.org/MolI/molsysviewer/issues/396)
open. [JupyterLab #20853](https://github.com/jupyterlab/jupyterlab/issues/20853)
describes a local patch and [#20854](https://github.com/jupyterlab/jupyterlab/issues/20854)
also remains open. Repeat the [nested control](replacement_20261231.md#p8-following-the-notebook-references)
against an upstream correction with the default extensions.

## Cold tab sensitivity

The [December 31 runs](tab_recovery_20261231.md#activation-and-input)
supplied 90 verified 181L switches. Each estimate subtracts work from
the same switch before taking nearest-rank p95. Scene savings stop at
the actual draw request arrival. These are optimistic scenarios with
the other intervals held fixed. They do not account for GPU overlap,
new dependencies or the cost of moving work to a different stage.

| Launch | Actual activation p95, ms | Removing gaps | Halving sections | Removing sections and pocket work | Full original check, ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| fixedAngle | 2,241 | 2,158 | 2,043 | 1,538 | 2,652 |
| contrast | 1,104 | 1,054 | 985 | 807 | 1,599 |
| angle2 | 1,314 | 1,256 | 1,200 | 988 | 1,819 |

Eliminating all measured gaps after load would miss one second on all
three launches. The highest-pressure run would still take 1,219 ms
even removing the whole post-load interval through the draw request
handler. Prioritize measuring section clipping, surface creation and
native load together. Preserve the visible surface, clipping, camera,
depth, picking and retirement in every comparison. Avoid adding a
second resident renderer just to meet this target.

## Decisions to review before 1.0

The development recommendation is to retain the scoped fixes. No
performance exception has been accepted. MolSysViewer owns the next
measurements. The principal maintainer decides which measured limits
are acceptable after reviewing the evidence.

| Scope | Development decision | Remaining check |
| --- | --- | --- |
| P1–P2 | Keep startup, binary transfer, cancellation and explicit fallback. Keep both scientific binding checks. | On the connected GPU repeat empty view, first file, first draw and first visible pick, cancellation and late replacement. C1 goals remain 10.72 and 21.13 s. |
| P3–P4 | Keep current navigation and the default dynamic budget. | Measure visible 181L, TcTIM and HP35 pacing, highlighting, scrub and Movie states on the dedicated display. |
| P5 | Keep explicit scientific ownership and the [wide-query controls](wide_queries_20261229.md). | Repeat first selection through visible highlighting with the same overlays and add-ons. Separate provider time. |
| P6 | Retain pin and follow. No promise of subsecond cold return. | Run the [#442 control](../pending_bugs/vulkan_collection_activation.md) on the connected display before the three matched notebook launches on each side. A lost context is a failed run. |
| P7–P8 | Preserve original deadlines, file integrity and object lifetime checks. | Verify the long-running installed receiver later, visible Qt recovery, capture, playback and native memory. Track the three Jupyter issues separately. |
| M1–M5 | Keep the panel boundary, ordered hashing and explicit cache release. Use the [previous omission checks](replacement_20261231.md) and the independent timer challenge. | Recheck churn, ownership and changed G5 paths after display fixes and before accepting limits. |

## Replay

Use the [inventory](../development_data.md#january-1-speed-and-maintenance)
for the offline replay. In fresh bounded scratch on Ixtlilton use
`MolI_dev@3.14`, the source and wheel inputs in `provenance.json`,
[the unit provider](../units_and_quantities.md#checking-the-unit-provider)
and the HP35 archives in `drivers/hpcheck.py.txt`. Replace retired work
paths in the driver copies. Export the two package trees with
`git archive` into `base` and `last`. Put the verified PyUnitWizard
installation in `provider`, MolSysMT with its add-on, native extension
and Recorda in `frozen`, and copy the observer and HP35 drivers to the
scratch root. Set `W` to that root. Use one CPU and one native thread
for the alternating HP35 runs.

```bash
python -B -m pytest --receptor=llm tests/test_state_structure_identity.py \
  tests/test_source_records.py tests/test_addon_read_only_actions.py \
  tests/test_addon_panel_endpoints.py tests/test_topology_cache.py \
  tests/integration/test_recorda_receiving.py
(cd molsysviewer/js && npm run build:harness)
MOLSYSVIEWER_JUPYTER_TEST=1 python -B -m pytest --receptor=llm \
  tests/test_jupyter_live_capture.py::test_live_jupyter_work_files \
  tests/test_jupyter_live_capture.py::test_live_popup_step_before_session_save \
  tests/test_viewer_collection.py::test_collection_popup_targets_in_jupyterlab \
  tests/test_viewer_collection.py::test_collection_switch_and_redisplay_in_jupyterlab
```

The normal popup entry checks two cycles. The archived `frames.py.txt`
and `long.py.txt` observers run 30 with a longer outer process allowance.
All interpreter and browser request deadlines stayed unchanged.
The host restarted during the original long run and a comparison.
The receipt excludes both interrupted sets. A fresh scientific test
export included the initially missing benchmark helpers.

Scoped reports cover 667 distinct pytest cases across the reviewed
revisions plus 122 JS cases. TypeScript and the runtime build passed.
Keep hosted checks, full suites, visible Qt/GPU, human acceptance,
editorial review and final package pairing separate.
