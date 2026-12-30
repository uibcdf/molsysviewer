# First selection and cold section application in 181L

Two follow-ups to the [P5 query study](wide_queries_20261229.md)
and [P6 tab study](vulkan_tabs_20261229.md) isolate work before
a verified draw. The first selection still takes longer after a
warm capture. The section experiment reduces a handler interval
but the switch target remains open.

## Selection during OpenCASTp work

Use the `addon-timing` driver at `74578c30` with MolSysViewer
`e4fd6d59`, MolSysMT `9c862563`, OpenCASTp `36f73891` and
PyUnitWizard 0.29.7. Each variant used three fresh kernels with
Chromium and llvmpipe. Each kernel accepted the first calculation
and cancelled the second. The previous study cancelled first.
The first selection here is atom 1 and the second is atom 0.

The first variant holds the worker until the capture completes.
The second adds an initial capture before starting the worker.
The third uses that same warm-up and lets the worker calculate.
The kernel checks that the entire selection interval lies inside
the provider call in the active case and before it in the held
case. The worker returns 17 features even after caller cancellation.
The cancelled task preserves the first result by identity.

The set interval covers the synchronous Python selection call.
The draw interval starts at its return and ends after the live
capture acknowledgement. It includes preparation, message delivery
and renderer work. It cannot isolate GPU execution or presentation.

| Variant | First set (ms) | First draw interval (ms) | First total (ms) | Second set (ms) | Second draw interval (ms) | Second total (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Held | 74.9 | 980.0 | 1054.9 | 12.1 | 46.5 | 59.1 |
| Held after warm capture | 41.2 | 1062.0 | 1103.2 | 15.6 | 49.6 | 62.8 |
| Active after warm capture | 49.1 | 1134.4 | 1204.7 | 19.2 | 59.2 | 75.3 |

Each column is a median of three observations. The first delay
persists with the order reversed, the worker held and the capture
warmed. The [first marked draw study](../pending_bugs/first_selection_vulkan_context_loss.md)
measures the initial selection projection and the first renderer
draw separately. The experiment
holds the order of atoms fixed within these nine kernels.

Every session verified the selected atom and frame 0 on the live
canvas, the same 30 atoms and 48 supporting spheres, removal on
disable and zero subscriptions after close. The deprecation warning
from the older OpenCASTp panel was absent in all nine kernels.

## The cold section

The [Vulkan tab driver](vulkan_tabs_20261229.md#thirty-switches-per-launch)
used the same package, inputs and renderer. The extra observer
measures the actual section handler, component options, focus
behaviour, owned clips, gizmo and handles. Intervals can nest.
The original control measured 225.9 ms for `setSections` at the
median. Mol* component options took 223.4 ms. Synchronizing owned
clips took 0.05 ms, the gizmo 1.4 ms and the handles 0.3 ms. The
focus behaviour updates are part of the options interval.

The candidate passed the existing [motion hint](181l_clip_cost_20261217.md)
on an incoming mount with one section. The hint changes the
initial progress interval of the Mol* tree update. This was a
scratch observer experiment. It leaves the product's handling of
initial sections intact.

| Launch | Section median (ms) | Click to active p95 (ms) | Verified switch median (ms) | Verified switch p95 (ms) |
| --- | ---: | ---: | ---: | ---: |
| Control | 225.9 | 1293.3 | 1266.4 | 1518.7 |
| Motion hint | 55.5 | 1153.3 | 1234.5 | 1528.1 |
| Motion hint, repeat | 54.8 | 1226.5 | 1258.4 | 1494.2 |
| Control, repeat | 225.6 | 1251.4 | 1244.5 | 1509.8 |

Each launch used 30 cold switches and included the first switch.
The p95 is observation 29 in ascending order. The section handler
saved about 170 ms in both comparisons. The complete switch p95
rose by 9.4 ms in the first pair and fell by 15.6 ms in the second.
The click-to-active p95 improved in both pairs and stayed above
one second. The experiment gives insufficient evidence to extend
the motion hint to initial application. The next useful comparison
is the whole incoming scene, including the pocket surface and
the point at which the queued work finishes. Keep the earlier
[Movie ordering control](cold_tabs_20261229.md#why-the-faster-trial-stayed-out).

Each launch preserved the four coordinate witnesses, cameras,
packet identity and the same plane in four Whole representations,
one region and the focus behaviour. The two handles and the disc
were present. The final A and B canvas readbacks were identical
across all launches. The second pair moved the section and rotated
it with real pointer input after timing. The changed position,
rotation, propagated clips and the two resulting images agreed
byte for byte between the two variants. The three image states
were distinct. Each session released all 31 controllers.

The first setup attempts exposed a missing fixture, a helper
outside the browser context and a diagnostic closure holding the
last controller. The observer now removes its hooks on disposal.
The first selection pilot reused a clock for two different
intervals. All nine reported sessions use independent clocks.
The focused checks passed 138 cases, skipped four and deselected
five. Hosted CI remains pending. The display was disconnected.
These are headless measurements.

## Repeat

Verify the [shared receipt](../development_data.md#december-29-selection-and-section-timing)
before reviewing its scripts. Run from the repository root in
`MolI_dev@3.14`.

```bash
set -euo pipefail
data=/fast_data_2/MolI/molsysviewer/local_data
study=qualification/pre-1.0/2026-12-29-selection-section
P="$data/$study"
rg "  $study/SHA256SUMS$" devguide/development_data.sha256 | (cd "$data" && sha256sum -c -)
(cd "$P" && sha256sum --check --quiet SHA256SUMS)
PYTHONPATH="$PWD" python -B "$P/verifyS.py.txt"
```

For new selections use the [P5 environment](wide_queries_20261229.md#replay)
and the OpenCASTp revision above. Set the three driver variables
explicitly for each fresh kernel.

```bash
export MOLSYSVIEWER_ADDON_REVERSE=1
for mode in reverse warm active; do
    for i in 1 2 3; do
        export MOLSYSVIEWER_ADDON_WARM=1 MOLSYSVIEWER_ADDON_ACTIVE=0
        if [ "$mode" = reverse ]; then export MOLSYSVIEWER_ADDON_WARM=0; fi
        if [ "$mode" = active ]; then export MOLSYSVIEWER_ADDON_ACTIVE=1; fi
        python -B tests/_jupyter_live_capture.py --profile addon-timing --output "$W/$mode$i"
    done
done
```

For the section experiment use the [Vulkan setup](vulkan_tabs_20261229.md#replay)
with the old package and the same verified inputs. Keep the JS
dependencies and the documentation fixture available to the
scratch driver. The two observers differ in the initial section
hint. The archived browser driver adds the two pointer gestures
after the timed switches. Use a fresh destination per run.

```bash
mkdir -p "$W/driver/tests"
ln -s "$PWD/docs" "$W/driver/docs"
ln -s "$PWD/molsysviewer" "$W/driver/molsysviewer"
cp tests/_jupyter_{live_capture,collection_budget}.py "$W/driver/tests/"
cp "$P/_jupyter_viewer_collection.mjs.txt" "$W/driver/tests/_jupyter_viewer_collection.mjs"
for mode in baseline motion; do
    cp "$P/$mode.mjs.txt" "$W/driver/tests/_jupyter_collection_stages.mjs"
    python -B "$W/driver/tests/_jupyter_live_capture.py" --profile collection-gpu-stages --output "$W/$mode"
    python -B -m devtools.benchmarks.opening_baseline "$W/$mode" --gpu-stages
done
```

Check the camera and section witnesses alongside the image hashes.
The runtime package stays fixed across the experiment. The additional
observation code belongs to the test driver.
