---
summary: Keep Python transfer replacement authoritative through preparation and connector callbacks
issue: MolI/molsysviewer#441
status: resolved
opened: 2026-12-31
closed: 2026-12-31
severity: high
verification: reproduced
area: [transport, popup, lifecycle]
guard: tests/test_array_native_transport.py::test_reentrant_replacement_keeps_the_new_transfer_and_never_queues_old_json
normative:
blocked_by: []
supersedes: []
---

# Replacing an in-flight structure on the sender

On `2a14e734` eleven tests reproduced a sender failure on the embedded
widget or its popup. A connector could start a newer load before raising
on an earlier begin or chunk. The exception handler then abandoned the
new transfer. A cancel callback could also start another load just
before the old JSON fallback. Replacing dialanine with pentalanine during
serialization could publish the obsolete projection. These are synchronous
callback reproductions. No wrong scientific result in a user session was
reported.

In `d9a92527` each endpoint reserves delivery while preparing a replacement
or JSON fallback. It releases the outgoing buffers before preparing the
next packet. A nested reservation supersedes its caller even when the
nested load finishes before returning. Scene commands wait for the new
structure. Send failures affect only the original transfer. A rejected
begin also needs a cancel because a connector can fail after forwarding it.

Run the [sender guard](../../tests/test_array_native_transport.py) with
`python -B -m pytest --receptor=llm tests/test_array_native_transport.py`
in `MolI_dev@3.14`. The [receiver](binary_transfer_ownership.md)
and [Chromium scenario](../../molsysviewer/js/tests/e2e/array-native-load.e2e.ts)
cover the other end. The [HP35 measurements](../performance/replacement_20261231.md)
separate cancellation, successful retry and JSON handoff. Physical
presentation is still part of C1.
