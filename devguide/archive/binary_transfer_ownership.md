---
summary: Foreign messages and retired callbacks can end a live binary structure transfer
issue: MolI/molsysviewer#440
status: resolved
opened: 2026-12-31
closed: 2026-12-31
severity: high
verification: reproduced
area: [transport, popup, lifecycle]
guard: molsysviewer/js/tests/unit/array-native-stream.test.ts
normative:
blocked_by: []
supersedes: []
---

# Binary structure transfer ownership

On `2dc264c2` a rejected foreign chunk with the same generation number
cleared the active receiver. The receiver also accepted a cancellation
for a different popup. If a load was already awaiting Mol*, cancellation,
replacement and disposal could still produce a completion event. An old
load failure could drop a new transfer after generation reuse. Nine Node
checks reproduced these cases. No incorrect scientific result in a
user session was reported.

The receiver now checks the view, session, stream, destination and
generation. A terminal event belongs to the exact active transfer,
including while Mol* finishes loading. The popup disposes the receiver
when leaving. A rejected foreign message stays local because the host
stamps the authenticated popup endpoint on outgoing events. Five relay
checks caught this second route during the fix. The caller still sees
the rejection. A current decoding or load failure still requests fallback.
Retirement prevents a stale verdict. It cannot undo work already
submitted to the renderer.

On the Python side both `True` and `1.0` compared equal to generation
`1`. Four failing acknowledgements demonstrated that an invalid event
could advance or terminate a transfer. The sender now requires an integer
generation and excludes booleans, just as it does for chunk indices.

## Verification

Use the [unit guard](../reporting_protocol.md#binary-structure-receiver-unit-guard)
and [Python tests](../../tests/test_structure_transfer.py). The
[Chromium check](../../molsysviewer/js/tests/e2e/array-native-load.e2e.ts)
keeps the previous structure through cancellation, rejects a late chunk,
retries and compares conventional and typed topology down to the native
sites and chemical identity. See the [development measurements](../performance/transfer_ownership_20261231.md)
for the separate JupyterLab interruption and recovery probes.
