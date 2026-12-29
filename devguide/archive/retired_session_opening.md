---
summary: A superseded session opening keeps its completion future reachable until cyclic collection.
issue: MolI/molsysviewer#430
status: resolved
opened: 2026-12-28
closed: 2026-12-28
severity: medium
verification: reproduced
area: [session, lifecycle]
guard: tests/test_async_opening.py::test_retired_opening_is_released_without_cyclic_collection
normative: devguide/studio_interaction_contract.md
blocked_by: []
supersedes: []
---

# Lifetime of a retired opening · resolved

[Forgejo #430](https://git.uibcdf.org/MolI/molsysviewer/issues/430)
surfaced while measuring HP35 cancellation in an IPython kernel.
After a smaller session replaced the pending request, its older reader
finished and the view had no current opening. A weak reference to the
retired operation still resolved. The direct task cancellation control
released both references.

## Cause and change

The completion future held an `OpeningCancelled` exception. Its traceback
reached the local `job` in `load_session_async`, which owned that same
future. The operation could therefore retain the destination and its
progress callback until cyclic collection. A separate small-system check
reproduced the cycle on close and both synchronous and asynchronous
replacement. Explicit collection released it. This finding concerns the
Python operation. [MolSysViewer #396](https://git.uibcdf.org/MolI/molsysviewer/issues/396)
tracks browser-side retention separately.

[7aec0ddd](https://git.uibcdf.org/MolI/molsysviewer/commit/7aec0ddd487b0153cfbf14e5ac0f672a20d360fe)
drops the local binding after retirement, preserving the original cause
on the public cancellation. Native computations can still finish later.
Closed views can have other cycles of their own.

## Regression control

The [test](../../tests/test_async_opening.py) closes a real destination
at the queued stage with automatic cyclic collection temporarily disabled.
It retains the public exception and checks its cause. After an event-loop
turn the view must be closed, its opening slot empty and the operation
weak reference dead. The last assertion failed on `68bdd4aa` and passed
with the fix. The [IPython control](../../tests/_jupyter_async_opening.py)
also interrupts readers already in flight and retries the original file.
See the [paired HP35 measurements](../performance/opening_lifetime_20261228.md)
for the separation between cancellation and actual reader return.
