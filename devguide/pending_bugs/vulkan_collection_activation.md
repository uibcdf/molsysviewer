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

Next compare the same browser with the dedicated display attached.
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
