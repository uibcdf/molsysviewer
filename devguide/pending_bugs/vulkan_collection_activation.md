---
summary: Diagnose intermittent WebGL loss and cold tab activation failure in the JupyterLab Vulkan check
issue: MolI/molsysviewer#442
status: open
opened: 2026-12-31
closed:
severity: medium
verification: measured
area: [jupyter, gpu, collection]
guard:
normative:
blocked_by: []
supersedes: []
---

# JupyterLab Vulkan startup and cold switching

Three [181L launches](../performance/replacement_20261231.md#p6-cold-programs-and-p3-input)
failed on Ixtlilton before the scheduled drag. Keep the original error
and process result from each in the [shared receipt](../development_data.md#december-31-structure-replacement).

| Run | First failure | What is still unknown |
| --- | --- | --- |
| tab1 | The renderer extension was null. | The observer did not check whether this context was lost. |
| tabA | WebGL reported a lost context before renderer verification. | Whether Chromium reset the GPU process, a controller retired, or a different condition caused the loss. |
| paced2 | The first B tab did not become selected within 35 seconds. | The active controller, first missing event and context state during the wait. |

## December 31 follow-up

Five fresh [failed switches](../performance/tab_recovery_20261231.md#vulkan-on-ixtlilton)
recorded a lost active context and a new GPU process. Four included
Chromium diagnostics showing an allocation failure in ANGLE Vulkan.
The two with the new browser observer confirmed that A remained
selected, attached and lost during the wait for B. Keep the three
earlier observations separate. Their logs lack this process evidence.

The [two-canvas reproducer](../../devtools/benchmarks/tab_contexts.mjs)
can lose the first context before uploading a buffer. Removing the
compositor flags passed that small control but still failed twice
in JupyterLab. Keep both routes explicit. The correction to
[incoming draw rejection](../archive/collection_draw_context.md)
protects a healthy outgoing canvas. It cannot restore a lost device.

## January 1 headless repeat

Chrome 159.0.8154.112 on Ixtlilton exposed only the RTX 2080 Ti
at `0000:03:00.0` through the Vulkan probe. The display was
disconnected. The [shared receipt](../development_data.md#january-1-chrome-15908154112-on-the-rtx)
records MolSysViewer `1906e21f`, MolSysMT `9c862563`, the checked
runtime and module hashes, and the two routes in separate launches.

The compositor route lost its first context twice. The second
control recorded `CONTEXT_LOST_WEBGL` (37442) and a 0 × 0 buffer
after the initial 1488 × 480 sample, before the first clear or
upload. Both CDP process samples agreed within each run. ANGLE
alone returned all 18 expected pixel samples twice. These checks
used only two WebGL2 canvases. The new observation identifies the
first failed check. It does not identify the cause of the loss.

The first ANGLE notebook completed 30 switches. Chrome had moved
into a separate application scope, so the service sampler missed
the GPU. A direct NVIDIA query showed PID 337710 on device 1.
Keep this trial diagnostic. An attempt to set the private bus
environment before calling systemd failed before launch. Setting
`DBUS_SESSION_BUS_ADDRESS=disabled:` inside the service restored
sampling. The remaining three notebook processes each completed
30 changes. The CDP and PCI samples agreed, all controllers cleared
and no active or attached canvas lost its context.

| Run | Click to active median / p95, ms | Full switch p95, ms | Changed draw intervals | Draw p95, ms |
| --- | ---: | ---: | ---: | ---: |
| tabs1 | 928 / 1,034 | 1,271 | 95 | 17.0 |
| tabs2 | 953 / 1,216 | 1,582 | 118 | 18.0 |
| tabs3 | 982 / 1,266 | 1,451 | 119 | 17.4 |
| tabs4 | 940 / 1,241 | 1,700 | 119 | 18.0 |

The last three runs verified seven or more positive graphics samples
each. The first motion sequence fell short of 100 intervals.
The one-second activation target remains open. Keep the ANGLE
route diagnostic given the earlier losses in JupyterLab. The
compositor failed before the notebook, so the current HP35
compositor series remains pending. The [separate HP35 ANGLE controls](../performance/hp35_angle_20270101.md)
completed all six openings without a GPU process change.

## Next check

Compare the same browser with the dedicated display attached.
Use the [visible and headless controls](../performance/display_checks_20270101.md)
on the same Chrome build. The January 1 adapter check exposed only
the intended RTX. The display was disconnected.
Run the [small control first](../performance/tab_recovery_20261231.md#replay).
Preserve the first GL error and process identity, then compare a
fresh browser build on the same adapter if the loss persists.

Do not pool these failures, disable GPU identity checks, extend the
deadline or retry silently. Recheck the same steps on the connected
display. Close after isolating the affected boundary and verifying
a correction or host disposition with a regression control.
