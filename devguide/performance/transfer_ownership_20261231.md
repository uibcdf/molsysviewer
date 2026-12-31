# Transfers, Studio and memory on Ixtlilton

Development evidence for the [speed and maintenance plan](../pre_1_0_speed_and_maintenance_plan.md),
2026-12-31. The [shared receipt](../development_data.md#december-31-transfer-ownership)
includes the observers and an offline verifier. All GPU observations below
used headless Chromium 159.0.8154.58 with ANGLE Vulkan on the RTX 2080 Ti
at `0000:03:00.0`. The dedicated display was disconnected. Keep physical
C1, visible Qt, the human review and installed producer qualification open.

| MolSysViewer tree | Runtime SHA-256 | Evidence |
| --- | --- | --- |
| `2dc264c2` | `55810092990d4f53e190c22f9351bd1afe10c08fb24caa9f05e6354c45e1dcbf` | Initial tab series and ordinary HP35 openings |
| `670a428f` | `925bd0f9f6c4a34948b1f4f4ffafb64f2d3dfdb2551a51a27beede37f8a43067` | Studio change, first selection and 30 recovery cycles |
| `67f4a9e7` | `c0ed93af927c6d7fc5d37aeafdfd0e337017d656b3b2d7f8a9471438e19c6dbf` | Transfer isolation, forced retry, JSON fallback and camera fields |

Use MolSysMT `77bb6c10f93a44452addbbd259a6eff5ba447637` for this
series, its previously checked native extension from `3cf36e50`,
PyUnitWizard 0.29.7 and the scripts' frozen Python inputs. The selection
study added OpenCASTp `36f73891` and recorded the local Rust input
separately. The 26 observed molecular modules across the runs matched
their source bytes. The receipt distinguishes the module sets and
the three runtime digests. It makes no claim about a published pair.

## Cold switches and the saved camera

The same probe observed three fresh 181L notebooks on each side of
the Studio change. Each alternated A and B 30 times. Each switch
constructed a new controller. All runs reproduced both camera and site
witnesses, allocated 603,656,490 bytes of staged WebGL resources and
released all observed controllers. The last run captured additional
camera snapshots on the final transport code.

| Launch in order | Full switch median / p95, ms | Click to active p95, ms | Add-on panel median, ms | CPU pressure at start / end, % |
| --- | ---: | ---: | ---: | ---: |
| timing1 | 1,253 / 1,719 | 1,227 | 52.15 | 12.8 / 4.5 |
| after1 | 1,261 / 1,747 | 1,210 | 12.90 | 2.7 / 16.3 |
| after2 | 1,816 / 2,383 | 1,999 | 16.45 | 14.6 / 38.4 |
| before2 | 2,524 / 4,185 | 3,310 | 87.90 | 38.4 / 43.9 |
| before3 | 2,683 / 4,148 | 3,399 | 88.70 | 43.9 / 48.7 |
| after3 | 1,151 / 2,776 | 2,154 | 12.60 | 47.9 / 7.8 |
| newpose | 1,117 / 1,476 | 1,092 | 12.00 | 4.7 / 7.7 |

Full time runs from before the automated click through the observed
canvas and previous controller retirement. Activation uses only the page
clock. CPU pressure is the host's Linux PSI `some avg10`. It varied
substantially during this series. Attribute the reduction in redundant
work to the code. These runs cannot establish an end-to-end speedup.

Every switch called `refreshAddonsPanel` 12 times. The
[controller](../../molsysviewer/js/src/managers/viewer-controller.ts)
now updates scene summaries independently of the add-on catalogue.
Workspace chrome refreshes fell from 15 to 5 on every switch. A runtime
update still rebuilds the catalogue. The [regression check](../../molsysviewer/js/tests/unit/scene-object-summaries.test.ts)
first failed with a redundant catalogue and chrome refresh. Keep this
separation and check the add-on lifecycle when adding new workspace inputs.

The first probe compared serialized snapshots including extra fields.
That comparison cannot establish a pose mismatch. The final probe compared
each **requested field** before setting the camera and after the draw.
In 29 of 30 switches the position, target and two radii needed correction.
All 30 final poses matched. Keep camera restoration. Median and p95 from
applying the pose through the verified draw were 15.85 and 21.90 ms.

In the final run, 26 of 30 activations took under one second. After old
controller disposal the next animation callback took 3.65 / 11.10 ms,
whereas the automation sample took 66.70 / 393.70 ms. A callback does
not measure physical presentation. All 210 switches issued 3,303 WebGL
uniform location calls apiece. The final median aggregate was 94.9 ms,
with a p95 of 122.6 ms. Timings nest and quantiles cannot be summed.
The one-second p95 target remains open even using activation alone.
MolSysViewer should repeat the cold path under matched load and profile
first-use programs before changing controller lifetime. The existing
one-active-view model bounds memory while users switch systems.

## First selection

Six fresh JupyterLab kernels selected 181L atoms 1 then 0. Three runs
included a warm-up capture. All 12 observations matched the requested
atom, camera, native marking, draw and reply order. No context was lost.
The OpenCASTp result contained the same 17 cavities, 30 lining atoms
and 48 spheres. Cancelling the second calculation preserved the first
result. Both subscriptions retired at close.

| From receipt to first marked draw | First atom, ms | Second atom, ms |
| --- | --- | --- |
| Cold | 150.7, 92.6, 56.4 | 23.0, 15.7, 22.3 |
| Warm-up capture | 79.1, 67.5, 125.6 | 40.7, 11.7, 21.6 |

The distributions overlap. Keep the [marking repair](../archive/first_selection_vulkan_context_loss.md)
and avoid adding a mandatory warm-up. These clocks exclude the Python
request and the presentation delay. Sustained interaction remains a
separate P3 measurement.

## HP35 opening and interruption

| Atoms | Median dispatch to draw / pick, s | Median session load / serialization / native load, s | Peak tree RSS range, MiB |
| ---: | ---: | ---: | ---: |
| 104,856 | 16.26 / 16.33 | 6.14 / 1.06 / 1.69 | 2,507–2,529 |
| 314,568 | 26.32 / 26.40 | 10.22 / 2.88 / 3.11 | 3,174–3,371 |

Three fresh kernels per size agreed on coordinates, frame 0, selection,
section, camera, both PNG digests and a native element pick. Both medians exceeded the
[C1 draw goals](opening_baseline_20261226.md) of 10.72 and 21.13 s. Use these as
headless diagnostics. Repeat C1 on its display with one provider and
matched inputs on both sides before making the performance decision.
Keep binary delivery as the default.

For [#440](../archive/binary_transfer_ownership.md), two additional live
controls interrupted the real AnyWidget sender. These are injected
connector conditions. No button-to-screen latency is inferred.

* At 314,568 atoms, after the first acknowledgement of 15,099,408 bytes,
  the sender replaced generation 1 instead of sending its second chunk.
  The receiver observed cancellation followed by generation 2, three
  chunks totalling 37,748,520 bytes and exactly one successful verdict
  for generation 2. The sender released generation 1 once. It took
  2,858 ms to send cancellation and 3,601 ms to return from starting
  the replacement. The current path prepares the replacement before
  retiring the old transfer.
* At 104,856 atoms the connector raised at the first data packet.
  The sender released the transfer once, started sending cancellation
  after 0.05 ms and entered JSON delivery after 832 ms. The browser saw
  cancellation, one JSON payload and no binary completion.

Both reopened the exact native scene except for the per-instance ID,
repeated both PNG hashes and released the controller. The quiet initial
opening and retry lacked a positive per-process SM sample. Both are kept
as diagnostics and their repeats supply the reported GPU evidence.

For large replacements, measure preparation and cancellation separately.
A user replacing an in-flight system can still wait seconds for the
cancellation message. Preserve the existing scene on a failed retry.
Test that constraint on a visible host before moving cancellation earlier.

## Object lifetime and Mol* tables

The [earlier 60-cycle study](navigation_recovery_20261231.md) found
growth even in a nested-widget control. This 30-cycle follow-up used
one kernel, 150 controllers, 180 draws and 60 native captures. Every
original and recovered PNG had the same decoded pixels. Frame 1, 62
sites, selection [0, 1, 2] and camera matched before and after capture.

After every clear and forced GC, zero of the observed controllers,
widget models, plugins, canvases, GL contexts, structures, molecular
models, x coordinate arrays and their buffers remained reachable via
weak references. Each class had 150 observations by the last cycle.
No comm object was exposed to that probe. No Python widget or tracked
Python owner remained. The final idle interval exceeded 30 seconds.

| Cycle | DOM nodes | JS heap used, MiB | Backing storage, MiB |
| ---: | ---: | ---: | ---: |
| 1 | 9,821 | 87.39 | 19.93 |
| 10 | 9,947 | 92.71 | 19.94 |
| 20 | 10,087 | 94.77 | 19.95 |
| 30 | 10,227 | 96.78 | 19.96 |

Growth of 14 nodes per cycle persisted. These observations narrow
[#396](https://git.uibcdf.org/MolI/molsysviewer/issues/396). They do
not rule out unobserved owners, allocations inside the driver, JupyterLab
state or the probe itself. Compare retaining paths at equal checkpoints
in the nested control and the molecular run. Keep observers bounded.

The [Mol* fixture](../../molsysviewer/js/tests/fixtures/molstar-component-cache.mjs)
used real native readers with absent, empty and populated chemical
component tables. The installed 5.13.1 reader retained 30 of 30 inputs
in each of the first two groups, none in the third. Offsets into larger
coordinate buffers kept 15 MiB alive. The adapter retained zero in all
three groups and preserved chemistry and saccharide results with both
identifier sources. The [guard](../../tests/test_molstar_compatibility.py)
checks consumed inputs. Keep the adapter until a candidate dependency
passes the same control unmodified. This experiment is distinct from
the browser heap observation. Local upstream master `3e4c9b42` and
tag `v5.13.1` at `a4e9cc79` were source references only.

## Maintenance decisions

The [history replay](../pre_1_0_speed_and_maintenance_plan.md#reproduce-the-change-history)
counts 131,208 product lines on `67f4a9e7`, 197 more than G5.
The counts above 1,000 and 2,000 lines remained at 24 and five.
Sixteen of 64 first-parent commits touched product source across 19 files.
The controller led churn with 113 added plus removed lines in five
commits, followed by the JSON loader (63), Python core (59) and
stream receiver (55). The most frequent pair, lazy projection and
Python core, changed together three times.

In **197 selected** JS unit checks, c8 measured 2,082 of 5,419 controller
lines and 186 of 470 observed branches. The stream receiver had 292/304
lines and 86/114 branches. Popup logic had 429/602 lines and 110/163
branches. The branch denominator depends on executed functions.
Keep these separate from whole-suite coverage.

The [existing ownership and omission exercises](movie_recovery_20261231.md#maintenance-review)
still apply. Chromium separately exercised the Studio handle and
[panel](../../molsysviewer/js/tests/e2e/group-panel-interaction.e2e.ts),
then [comparison](../../molsysviewer/js/tests/e2e/trajectory-comparison.e2e.ts)
with 1,904 reordered TcTIM pairs. Right atom 14 mapped to left 1935,
left 62 was unmatched, left 1932 mapped to right 969. The saved camera
pair was recovered. After tightening foreign-error handling we rebuilt
and repeated the binary loader, popup bootstrap and canvas mirror
checks, including late replies, a visible retry in Chromium, native
picks, both camera directions and stopped trajectory geometry. These
five browser scenarios used software rendering. Their fixture bridges
select their own Python paths. Attribute the frozen provider only to
the separately verified Jupyter runs.

| Owner and optimization | Bound and invalidation | Decision and smallest relevant check |
| --- | --- | --- |
| Studio scene updates | Message map in the controller. Catalogue updates follow the runtime and workspace actions. | Keep the narrower refresh. Recheck the scene-summary guard if workspace inputs expand. |
| Structure transfer | One active transfer per endpoint. Python owns fallback and release. The receiver retires the exact load, including pending callbacks. | [#440](../archive/binary_transfer_ownership.md) covers wrong endpoints, IDs, generation reuse and current failures. Maintain both sides together. |
| Lazy molecular projection and ordered atom lookup | One source revision. Release JSON on close. Invalidate identity and lookup on a system change. | Keep lazy JSON for fallback. Use [lazy projection](../../tests/test_lazy_molecular_projection.py) and [coordinate edits](../../tests/test_coordinate_edits.py) when revisiting eager work. |
| Typed topology and collection reuse | Two default-off experiments. Collection cache limited to four entries and 64 MiB, evicted on owner departure or revision. | The [matched experiment](topology_reuse_20261226.md) does not justify promotion. Re-evaluate or remove after C1 with the [cache tests](../../tests/test_topology_cache.py). |
| Interaction signatures | Result identity plus system revision. Views of one analysis share a digest. Reload changes its key and scientific deletion clears it. | [New control](../../tests/test_interactions_scene.py) checks two objects, frame change, replacement and deletion. Retain while multiple objects share an analysis. |
| Dynamic memberships and measurements | 512 memberships per view. Invalidate on edits or freezing. Repair changed frames of complete series, recompute incomplete ones. | Keep the [trajectory limit](trajectory_20261229.md). Recheck [region](../../tests/test_dynamic_regions.py) and [measurement](../../tests/test_measurements.py) results before changing residency. |
| Scalar legend | One per owner, range identity, revision and value digest. Preview limited to 256 colours. | [Mutation test](../../tests/test_scalar_properties.py) covers a disposable copy of the palette and bounds. Revisit when changing scale metadata. |
| Publication SVG | One proof, up to 2 MiB. Larger or raster-only results bypass it. | Keep [measured reuse](publication_vectors_20261230.md) across formats with its [guard](../../tests/test_publication_proof.py). |
| Native component tables | Weak ownership by the adapted native reader. | Retire on an upstream pass of the chemistry and lifetime guard above. |

The Python transfer and opening group passed 122 tests. The scientific
cache, add-on endpoint and public API group passed 201. The independent
Mol* check passed. These were scoped local runs. No public API, package
minimum, scientific default or experimental switch was changed. Keep
the final maintenance decision open until the speed decisions and
remaining host observations are available.

## Replay

1. [Verify the receipt](../development_data.md#december-31-transfer-ownership).
   Its summary reports median and nearest-rank p95 for clock pairs.
   Check `observed-sources.json` for per-module digests and
   `drivers/history.py.txt` for the three source counts.
2. Use fresh scratch and clean source exports for new measurements.
   Read `drivers/freeze.sh.txt` and `drivers/types.sh.txt` for the exact
   provider setup. Set a new `W`, replace the temporary paths, remove
   historical service waits and prepare per-run driver folders with
   their own `tests` and the selected package and docs as siblings.
   Strip the final `.txt` suffix on driver copies. The memory run used
   an archive of `670a428f` in `W/mem`. The pose driver replaces only
   the clock observer in the probe folder. Never run in the receipt.
3. Use the Ixtlilton procedures, a bounded cgroup per run and one
   graphics probe at a time. The recorded runs used at most four CPUs,
   12 GiB and single-threaded numerical libraries. Match the browser
   PID, device, positive SM observations and cleanup before attribution.
   Use `drivers/profile.sh.txt` and `switches.sh.txt` for the comparison,
   `post.sh.txt` for the final pose and `mark.sh.txt` for first selection.
   The lifetime observer adds weak references without saving objects.
4. The ordinary HP35 driver uses `MOLSYSVIEWER_HP35_VULKAN=1` only for
   `scale-baseline`. Retain three qualified launches per size in
   `large-1` through `xlarge-3`. Run
   `python -B -m devtools.benchmarks.opening_baseline "$R" --vulkan-hp35`.
   The default reducer still requires the tab control. Use the separate
   interrupt driver and verifier only for deliberately interrupted runs.
5. For the defect alone, follow the [short receiver check](../reporting_protocol.md#binary-structure-receiver-unit-guard)
   and run `python -B -m pytest --receptor=llm tests/test_structure_transfer.py`
   in the development environment. See the verified browser driver for the
   three affected Chromium cases. Hosted gates and full-suite runs stay
   at the agreed later checkpoint.
