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

Use the [replay](../performance/replacement_20261231.md#replay) in
fresh sessions. Compare the standard and instrumented stage observers.
Record context events, selected tab, active surface, controller count
and browser process state at the first failure. The [driver](../../tests/_jupyter_viewer_collection.mjs)
now reports an explicit renderer failure and collects the selection
diagnostic on a timeout. Two subsequent successes had empty event logs.
They leave all three earlier observations open.

Do not pool these failures, disable GPU identity checks, extend the
deadline or retry silently. Recheck the same steps on the connected
display. Close after isolating the affected boundary and verifying
a correction or host disposition with a regression control.
