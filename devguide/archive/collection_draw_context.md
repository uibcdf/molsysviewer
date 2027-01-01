---
summary: Reject a lost collection canvas through acknowledgement of the requested draw
issue: MolI/molsysviewer#443
status: resolved
opened: 2026-12-31
closed: 2026-12-31
severity: high
verification: reproduced
area: [jupyter, gpu, collection]
guard: tests/test_viewer_collection.py::test_collection_switch_and_redisplay_in_jupyterlab
normative:
blocked_by: []
supersedes: []
---

# Losing the incoming canvas while switching tabs

On `daef4a43` the actual notebook could accept a lost Reference
canvas if WebGL failed after drawing frame 5 and before the controller
returned that frame. Loss during a paused draw exhausted the request
deadline. Both reproductions used `WEBGL_lose_context` in Chromium.
They test a failure of the incoming canvas while the existing one
is still healthy.

## Resolution

In `351ed8ff`, [the draw guard](../../molsysviewer/js/src/managers/canvas-draw.ts)
listens to the incoming context throughout the request and checks its
native state before returning. It removes its subscription on every
outcome. Cancellation removes the pending draw ticket. A live canvas
keeps its own restoration path.

The [notebook guard](../../tests/_jupyter_viewer_collection.mjs) requires
`renderer_refused` for loss before, during and immediately after drawing.
The original Pentalanine surface stayed on frame 2. The next healthy
activation restored frame 5 and the requested camera. All three rejected
controllers, their canvases and WebGL contexts became unreachable.
See the [receiving record](../performance/tab_recovery_20261231.md#rejected-tabs).

A device reset can damage both tabs. That case remains in
[Forgejo #442](../pending_bugs/vulkan_collection_activation.md).
