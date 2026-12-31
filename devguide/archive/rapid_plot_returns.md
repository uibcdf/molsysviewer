---
summary: Returning quickly to a frame can leave Python and the drawn dynamic region on different atom sets
issue: MolI/molsysviewer#439
status: resolved
opened: 2026-12-31
closed: 2026-12-31
severity: high
verification: reproduced
area: [trajectory, regions, capture]
guard: molsysviewer/js/tests/unit/viewer-controller-message-refresh.test.ts
normative:
blocked_by: []
supersedes: []
---

# Rapid plot returns

On `9e817950` a user could move between the two ends of a trajectory
and see the correct molecular frame with a different atom list in
Python. The first accepted draw on local frame 9 of pentalanine
contained atoms 1 through 8 and 11. Python held atoms 1 through 8
and 9, the answer for frame 0, even 380 ms later. The region was
dynamic throughout. [#438](dynamic_freeze_draw.md) concerns a freeze.

## Resolution

MolSysViewer `c8b9d592` fixes the ordering of both messages and input.
The controller used to reuse any outstanding request for the requested
index. Python updates membership in request order. After A, B, A the
last request now covers A even when the earlier A is still outstanding.
At most two requests run concurrently. An obsolete reply retires its
own request without projecting an earlier result.

Two more cases appeared under repeated input. A previous projection
could reset the range under the next key. And a local seek could
produce a matching draw before earlier Python projections arrived.
The range retains its pending input. A live plot sends one command
through the existing Studio action path. Its last addressed result
releases the draw check. Offline plots seek locally.

The controller guard checks four reply orders, superseded actions,
rejection and local navigation. The range guard is in
[`trajectory-plot-overlay.test.ts`](../../molsysviewer/js/tests/unit/trajectory-plot-overlay.test.ts).
[`test_panel_action_dispatch.py`](../../tests/test_panel_action_dispatch.py)
checks the recipient and order of the Python reply.
The [Chromium check](../../molsysviewer/js/tests/e2e/trajectory-plot-authority-scenarios.ts)
requires a single identified seek and completion on the originating
surface. Local DataCards run without a Python recipient.
The [live replay](../performance/navigation_recovery_20261231.md)
compares the actual native component and Python membership with
the coordinates at the first accepted draw.
