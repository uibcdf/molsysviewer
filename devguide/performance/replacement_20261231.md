# Structure replacement, cold tabs and widget lifetime

On December 31, 2026, [#441](../archive/python_transfer_replacement.md)
fixed a sender defect on the widget and popup. The [previous study](transfer_ownership_20261231.md)
had isolated the browser receiver and reported seconds of waiting
for cancellation on HP35. These development checks cover the
[performance and maintenance plan](../pre_1_0_speed_and_maintenance_plan.md)
on Linux, Python 3.14 and JupyterLab. Physical presentation, the human
walkthrough and the installed pair remain open.

## P2 replacement and failure

We compared `2a14e734219454b0ef13b5f57a99254e5394966f` with
`c4b205332da8c56b8a824a1c7f4b6fc44c425773`. The latter includes
`d9a92527` for transfer ownership and a separate normalization change
for exact scalar columns and string IDs. We kept both experimental
topology switches off.

Each comparison used three fresh processes per side, alternating the
order of each pair. The same MolSysMT revision
`77bb6c10f93a44452addbbd259a6eff5ba447637` and PyUnitWizard 0.29.7
served both. The MolSysMT extension came from the verified wheel of
`3cf36e50`, SHA-256 of the extension
`ccc6c90705b87ffd1a0d453fcbbbc0ad92e3221216a751e582ede35831b81fdf`.
See the [shared receipt](../development_data.md#december-31-structure-replacement)
for the actual module hashes. Chrome 159.0.8154.58 ran headless ANGLE
Vulkan on the RTX 2080 Ti at `0000:03:00.0`. The runtime digest remained
`c0ed93af927c6d7fc5d37aeafdfd0e337017d656b3b2d7f8a9471438e19c6dbf`.
All 12 display connectors were disconnected.

### When does a replacement take effect?

The isolated sender opened the saved system, checked coordinates
against the fixture and verified the selected atoms. A recording
connector accepted the begin packet without acknowledging it. We then
requested the same projection again and compared the entire metadata
digest and every array digest across both sends and both revisions.
All matched. The numbers are medians in milliseconds except peak RSS.

| Atoms | Tree | First begin | Cancel sent | Second begin | Peak process MiB |
| ---: | --- | ---: | ---: | ---: | ---: |
| 104,856 | Before | 904.60 | 887.74 | 913.34 | 592.54 |
| 104,856 | After | 841.51 | 6.60 | 857.69 | 592.07 |
| 314,568 | Before | 2724.04 | 2743.39 | 2811.24 | 1036.45 |
| 314,568 | After | 2575.71 | 25.30 | 2632.43 | 1030.70 |

On the large input a separate instrumented sample attributed almost
all preparation to the inventory. Atom and residue IDs each took
roughly 95 ms to normalize. Exact string lists now use Python integer
parsing in bulk and exact object arrays can detach their scalar columns
directly. Invalid identifiers still receive their per-row defaults.
There is no new persistent copy. Keep the data contract in
[the encoder tests](../../tests/loaders/test_array_native_molsys.py).

### Interrupting a live notebook

At 314,568 atoms the connector interrupted generation 1 at the second
packet and immediately requested a replacement. At 104,856 atoms it
rejected the first packet and forced the JSON path. Times below start
at that interruption. Receipt uses the browser and kernel wall clocks
on the same machine. The two sender intervals use the kernel monotonic
clock. The last column measures the start of JSON delivery or the return
from sending the replacement begin packet.

| Path | Tree | Cancel sent, ms | Browser received cancel, ms | Replacement, ms |
| --- | --- | ---: | ---: | ---: |
| Retry | Before | 3474.18 | 3543.49 | 4446.98 |
| Retry | After | 38.78 | 140.87 | 3461.25 |
| JSON | Before | 0.07 | 142.09 | 889.56 |
| JSON | After | 0.15 | 110.95 | 746.25 |

All 12 runs released the old transfer exactly once. The receiver got
one cancel and either three new chunks with one completion or one JSON
load. The native scene, frame, sections, coordinates, selection and
planes matched across runs after excluding the instance ID. The first
hit was a molecular element. Both camera checks and both PNG digests
matched. No controller survived. Process-tree RSS medians rose by
3.37 MiB for retry and 41.93 MiB for JSON. Host load varied, so use
the order and identity results to justify the fix. These interrupted
sessions do not establish the ordinary C1 opening targets.

The [Chromium control](../../molsysviewer/js/tests/e2e/array-native-load.e2e.ts)
also cancelled an incoming generation, failed its retry, rejected both
late packets and preserved the previously committed Mol* structure
and model through the failure. The next load succeeded. Use the
physical monitor to verify the visible response to interruption,
including previously drawn content and the first hit after recovery.

## P6 cold programs and P3 input

Three pairs of independent launches used the same runtime and 181L
packet on the same provider. They alternated between the existing
scene clock and an extended WebGL observer. Each launch performed
30 cold switches at 1920 × 1080, DPR 1 and a 1488 × 480 drawing buffer.
Both views matched the four sampled coordinates. Every requested camera
field matched after drawing, and zero retired controllers survived.

| Run | Activation p95, ms | Through sampling p95, ms | Load complete to draw request handler, median ms | First location per program, median ms | Remaining locations, median ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| normal1 | 1154 | 1656 | 427 | — | — |
| gl1 | 1199 | 1687 | 426 | 135 | 4.9 |
| gl2 | 1240 | 1770 | 422 | 148 | 4.7 |
| normal2 | 1280 | 1883 | 435 | — | — |
| normal3 | 1293 | 1805 | 436 | — | — |
| gl3 | 1354 | 1655 | 451 | 149 | 5.0 |

Every instrumented switch made 3,303 uniform and 135 attribute
location queries after controller creation. The observer counted
the first query it saw for each program once across both APIs.
Only 35 queries were first. Waiting on previous work may contribute to
a synchronous call. The duration cannot be attributed wholly to shader
compilation. Keep the installed Mol* 5.13.1 lookup path. Even eliminating
the remaining 3,403 calls would save little against the one-second
target. Revisit the program variants required during scene replay
before considering resource sharing between contexts. The local Mol*
checkout was on master at `3e4c9b428`. The reference tag v5.13.1
points to `a4e9cc794`. Only the installed dependency supplied the runtime.

The serial driver checked all 720 camera changes. Despite a 60 Hz
schedule, awaiting each browser mouse command limited delivery to about
20 moves per second. The six p95 intervals between changed draws were
51.1–83.6 ms. The p95 interval from a received move to its application
draw was 3.1–3.3 ms. These intervals answer different questions.

The [paced driver](../../tests/_jupyter_sustained_orbit.mjs) sends
120 trusted mouse moves through the Chromium debugging protocol over
two seconds. It schedules the next move independently of delivery and
drawing. The [reducer](../../devtools/benchmarks/sustained_orbit.py)
checks the ordered path, the rotation of the eye and up vectors around
the screen vertical for each changed draw, the remaining camera fields
and the final return to the saved pose. Pointer counts omit the drag
origin. A delivered event can follow several commands and a camera
draw can follow several events.

| Launch | Last command, ms | Moves received | Changed draws | Draw interval p95, ms | Latest received input to draw p95, ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| paced1 | 1998.6 | 111 | 108 | 23.0 | 3.5 |
| pacedB | 1999.1 | 109 | 108 | 23.1 | 3.5 |
| paced3 | 1998.9 | 114 | 114 | 21.6 | 2.9 |

All 330 changed draws matched. The draw intervals exceed the 16.7 ms
physical navigation objective. The physical metric still requires
presentation timestamps and dropped frames on a connected display.
Neither the event counts nor Mol* `didDraw` give that result.

Three additional launches failed before the orbit. In `tab1` the
debug renderer extension was unavailable. In `tabA` the context was
already lost at verification. In `paced2` selection of B did not
arrive within 35 seconds. None contributes timing samples. The last
two successful launches used the new diagnostics and recorded no
context events. Track these observations under
[#442](../pending_bugs/vulkan_collection_activation.md).

## P8 following the notebook references

In a fresh JupyterLab page we sampled real kernel comms by weak
reference while the collection was drawing. After closing the views,
clearing the outputs and collecting garbage we inspected the surviving
objects. Ten cycles used 50 controllers, 60 draws and 20 captures.
Every original and recovered PNG produced the same decoded pixel
digest. Frame 1, 62 atoms, selection [0, 1, 2] and both cameras matched.
Python reported no live tracked views and no extra registered widgets.

All 50 sampled controllers, widget adapters, plugins, WebGL canvases
and contexts, structures, molecular models, coordinate arrays and
their buffers were gone. The browser still held 200 disposed comms,
20 disconnected parent elements and 50 disconnected child output
elements. These are distinct from the graphics canvases. DOM nodes
grew from 9,889 after cycle 1 to 10,015 after cycle 10. Used JS heap
grew from 87.47 to 92.78 MiB. Keep [#396](https://git.uibcdf.org/MolI/molsysviewer/issues/396)
open.

Two controls repeated the nested AnyWidget mounts without importing
MolSysViewer. The first used a widget update to signal completion. The
second used a file acknowledgement from the browser. A preliminary
attempt with a fixed sleep closed a model before rendering and was
discarded.

| Ten cycles | Kernel futures | Surviving child views | Distinct child models | Distinct child comms | Unrelated objects alive |
| --- | ---: | ---: | ---: | ---: | ---: |
| Widget acknowledgement | 21 | 50 | 40 | 40 | 0 |
| Browser acknowledgement | 1 | 50 | 40 | 40 | 0 |

The controls reused a child model for one of the mounts per cycle.
Changing the acknowledgement isolated the effect of pending futures.
The in-memory heap probe excluded weak edges. Allowing conditional
edges exposed paths through a live kernel connection, a signal slot,
a comm's close callback, the widget model and a view. The same sequence
appeared in the molecular output. This is consistent with
[JupyterLab #20854](https://github.com/jupyterlab/jupyterlab/issues/20854).
The trace alone cannot attribute all growth to that path.
[JupyterLab #20853](https://github.com/jupyterlab/jupyterlab/issues/20853)
tracks cell toolbar disposal separately. Neither host issue has a
verified fix here. Keep cleanup in the existing public widget lifecycle
and repeat both controls after an upstream change. Save only aggregate
counts and structural edge paths. The probes discard the raw snapshots.

## Maintenance and regression checks

| Boundary | Owner and invalidation | Smallest useful check |
| --- | --- | --- |
| Replacement and fallback | [Transfer manager](../../molsysviewer/transport/transfer.py) holds one reservation per endpoint during preparation. A newer request invalidates it, even on synchronous completion. [View](../../molsysviewer/viewer/core.py) checks the projection revision, endpoint and lifetime again. | [Nested completion and connector failure](../../tests/test_array_native_transport.py) on the primary and popup. |
| Scene order | The endpoint queue waits during preparation and active transmission. The receiver can apply the deferred commands after the new structure. | A scene message arrives from inside the cancel handler behind a previously queued message. Both must arrive in order. |
| Structural chunks | The transport now slices whole frames in one function. Encoders still own scientific defaults and units. | Five frames at two per packet must retain the last partial packet, original bytes, memory sharing and descriptors. |
| Scientific identity | A changed projection cannot start a retired load or JSON delivery. The browser must retain its committed model when a replacement fails. | Replace dialanine with pentalanine during serialization on return and exception. Reject the next chunk in the Chromium scenario. |

Three temporary copies independently removed reservation ownership,
the preparation barrier or the identity check on a failed chunk. The
expected two, one and two cases failed respectively. The chunk selector
matched the directory name as well as the parameter. The XML identifies
both failing nodes and the eight unaffected cases. No altered source
entered the runtime. Check the full suites and hosted gates at the
agreed plan boundary.

## Replay

1. Verify the [388-file receipt](../development_data.md#december-31-structure-replacement)
   and reproduce its summary first. It covers 291 distinct passing
   Python cases across overlapping runs. The TypeScript check and
   Chromium array load scenario passed separately. The sender guards
   can be run from `MolI_dev@3.14` with
   `python -B -m pytest --receptor=llm tests/test_array_native_transport.py tests/test_structure_transfer.py tests/test_sustained_orbit.py`.
2. Use clean exports for the two trees and fresh scratch for reruns.
   Read `drivers/init.sh.txt`, `sources.json` and the recorded environment
   in `drivers/ratecheck.sh.txt`. Replace the old paths, keep the verified
   provider first on the Python path and check its actual imports in
   the kernel. Follow the Ixtlilton GPU procedure with a separate bounded
   service per experiment, at most four CPUs and single-threaded numerical
   libraries. Confirm the adapter, positive graphics samples in the service
   and cleanup. Keep the two topology switches unset.
3. With the Vulkan environment and a fresh output path, use the command
   below for the current diagnostic. To repeat the exact observation
   copy the files in `drivers/pace` to the isolated test directory,
   removing their final `.txt` suffix. These add module hashes and
   timing for UI updates, shader locations, camera restore and disposal.
   See `short-orbit` and `gl-orbit` for the serial controls. Use separate
   clean processes for every trial and retain failed starts separately.

   ```bash
   export MOLSYSVIEWER_COLLECTION_VULKAN=1 MOLSYSVIEWER_BENCHMARK_ORBIT=1
   python -B tests/_jupyter_live_capture.py --profile collection-gpu-stages --output "$out"
   python -B -m devtools.benchmarks.opening_baseline "$out" --gpu-work
   ```

4. Use the recorded sender and interruption drivers for HP35. For the retention comparison use
   `memory-driver`, `sync-driver` and `acknowledge-driver` in separate
   JupyterLab processes. Keep raw heap snapshots out of the receipt.
