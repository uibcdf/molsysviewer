---
summary: A trajectory keyboard check can press End before the exported slider reflects a click.
issue: MolI/molsysviewer#428
status: resolved
opened: 2026-12-28
closed: 2026-12-28
severity: medium
verification: reproduced
area: [trajectory, testing]
guard: molsysviewer/js/tests/e2e/trajectory-plot.e2e.ts
normative: devguide/reporting_protocol.md
blocked_by: []
supersedes: []
---

# Keyboard navigation after an exported plot click · resolved

[Forgejo #428](https://git.uibcdf.org/MolI/molsysviewer/issues/428)
concerns the [trajectory browser test](../reporting_protocol.md#trajectory-plot-authority-browser-guard-profile).
On `e3694c24` the independent HTML page reached index 1 and its molecular
coordinates after a click. After End, waiting for index 2 and its
coordinates timed out. The notebook and popup had passed. The first run
did not record keyboard events.

## Reproduction

Export the authority fixture at index 2. On the exported page click
sample 1, wait for the molecular index and coordinates, then press End
on the range. Repeat after each successful return to 2. Record the current
controller, the focused element, the pending frame count, the range
value and native keyboard and input events. Keep the Python authority
out of this independent playback.

In a separate repeat, 16 cycles passed. At keydown on cycle 17 the
same focused range still had value 2. The molecular index was 1 with
one frame pending. The browser delivered both key events without
cancellation. A range already at its maximum emitted no input event.
The plot subscriber then set the value to 1. The pending count fell
to zero and the controller stayed at 1. See
[the trace](../development_data.md#december-28-source-checks).
This explains a reproducible race in the test. The original timeout
alone cannot establish its precise timing or a defect in key handling.

## Resolution

The [scenario](../../molsysviewer/js/tests/e2e/trajectory-plot-authority-scenarios.ts)
checks the exported controller identity, index, coordinates of every
atom, slider and accessible structure label in the same observation.
It requires index 1 on the focused slider before End and index 2 after.
The original deadline, independent bootstrap, real click and key,
Python callback counts and no-session checks remain in force.
A separate repetition on the earlier file passed all 22 cycles with
one input per key. The complete scenario on `1e47857e` passed with a
fresh export, including the 15 precision controls.
