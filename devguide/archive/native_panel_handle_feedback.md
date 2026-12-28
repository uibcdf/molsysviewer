---
summary: Report the final drawer state to embedding hosts on native handle closes.
issue: MolI/molsysviewer#415
status: resolved
opened: 2026-12-26
closed: 2026-12-27
severity: medium
verification: measured
area: [studio, embedding]
guard: molsysviewer/js/tests/e2e/group-panel-interaction.e2e.ts
normative:
blocked_by: []
supersedes: []
---

# Native handle notifications

## Resolution

[MolSysSketcher #67](https://git.uibcdf.org/MolI/molsyssketcher/issues/67)
uses the controller callback to resize its embedded molecular canvas.
In Chromium the first six handle clicks produced six correct active
states but only three notifications. The close branch returned early.
The controller now publishes once after either change. The nested close
of the other drawer stays silent. The N and W shortcuts take the same
direct switch path.

The [browser guard](../../molsysviewer/js/tests/e2e/group-panel-interaction.e2e.ts)
compared ten handle clicks and three keyboard operations with the actual
active panel in Chromium and Mol*. Each close reported a null panel and
`expanded: false`. Each switch reported its destination alone. Repeat
with the [browser entry](../reporting_protocol.md#native-panel-handle-browser-guard-profile).
The consumer's Qt application remains an independent receiving surface.
