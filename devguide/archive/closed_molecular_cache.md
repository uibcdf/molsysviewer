---
summary: A closed View retains a full molecular JSON projection after fallback.
issue: MolI/molsysviewer#431
status: resolved
opened: 2026-12-28
closed: 2026-12-28
severity: medium
verification: reproduced
area: [transport, lifecycle]
guard: tests/test_array_native_transport.py::test_close_releases_json_projection_while_the_molecular_source_remains_available
normative: devguide/data_plane_architecture.md
blocked_by: []
supersedes: []
---

# Molecular JSON retained after close · resolved

[Forgejo #431](https://git.uibcdf.org/MolI/molsysviewer/issues/431)
surfaced when a client rejected the first binary chunk. The sender had
released the transfer and ignored late acknowledgements. A notebook
variable still held the closed view and its memoized JSON projection.
Collecting cycles left this second copy of the molecular data reachable.
An endpoint without binary support had the same effect.

[0d3b06df](https://git.uibcdf.org/MolI/molsysviewer/commit/0d3b06df6998a7bcfdba1520da45d726eabbca4a)
retires the cache during close after cancelling the transfers. The
[projection](../../molsysviewer/transport/lazy_molecular.py) retains its
builder and revision check. An explicit read can rebuild a defensive copy
without keeping it. An active view still has its normal memoization.

The [dialanine guard](../../tests/test_array_native_transport.py) failed
on `7aec0ddd` with the cache still populated. It checks the retained source,
equality of a later read and release of the projection cache. The same
file checks that closing after binary delivery never invokes the JSON
builder. A [separate test](../../tests/test_lazy_molecular_projection.py)
rejects stale reads. The [HP35 study](../performance/opening_lifetime_20261228.md)
measures process memory at the sender boundary. Building a large JSON
projection still requires substantial temporary memory.
