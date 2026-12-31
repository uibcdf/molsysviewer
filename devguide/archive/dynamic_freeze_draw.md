---
summary: Wait for the correlated region reply before accepting a frozen frame
issue: MolI/molsysviewer#438
status: resolved
opened: 2026-12-31
closed: 2026-12-31
severity: medium
verification: reproduced
area: [trajectory, regions, capture]
guard: molsysviewer/js/tests/unit/viewer-controller-message-refresh.test.ts
normative:
blocked_by: []
supersedes: []
---

# Wait for the correlated region reply before accepting a frozen frame

A static summary could release the frame while a region reply was outstanding. The first accepted draw showed the previous membership on all three initial runs. Commit `b227bd9c` retains the draw dependency until the reply is processed. In 306 live keyboard steps every accepted draw agreed with the kernel and native component. The cross-frame freeze and pending close also passed in the popup. The 25 ms budget still triggered in two sessions. Scientific query latency remains a separate performance task.

The [December 31 study](../performance/movie_recovery_20261231.md)
records the inputs, timing, observed state and repeat procedure.
