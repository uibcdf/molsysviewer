---
summary: A closed Studio panel opens over a new molecular canvas.
issue: MolI/molsysviewer#426
status: resolved
opened: 2026-12-28
closed: 2026-12-28
severity: medium
verification: reproduced
area: [studio, popup]
guard: tests/test_panel_mode_request.py::test_panel_feedback_never_navigates_a_new_endpoint
normative: devguide/canvas_popup_contract.md
blocked_by: []
supersedes: []
---

# Studio state on a new canvas · resolved

[Forgejo #426](https://git.uibcdf.org/MolI/molsysviewer/issues/426)
surfaced during the [development checks](../pre_1_0_consolidation_plan.md#development-checks-g5).

## Reproduction

Run the [popup mirror](../reporting_protocol.md#independent-scientific-popup-mirror-browser-guard-profile)
on `0334ce2d`. The real pentalanine authority received the primary drag,
wheel, focus and reset. The first popup drag timed out waiting for the
local camera to move, before the comparison between cameras.

In a separate observation the popup controller owned the expected
960 × 720 canvas. Both ends of the drag, including the press at
(528, 432), hit the System hierarchy. The camera stayed still through
release. Studio was already open when loading finished. The observed
sequence was `set_workspace("core")`, `selectWorkspace("core")` and
`setPanelMode("navigate", true)`.

## Resolution

The [fix](https://git.uibcdf.org/MolI/molsysviewer/commit/3e7c7991d615f75864ae8f7d9d0313fc768d913c)
leaves the last panel report available for queries. It removes the
navigation command derived from that report. The Python guard failed
before the fix and now checks both a closed core panel and a reported
add-on across canvas, binary bootstrap, detached panel, reconnect and
HTML projections. [Initial navigation](initial_workspace_navigation.md)
and [native handle reports](native_panel_handle_feedback.md) retain
their separate owners.

The browser guard checks which element receives the first press on
each canvas and retains the original pointer path, movement threshold
and deadlines. On `e3694c24` the popup drag moved the camera and the
other canvas received its viewpoint. Wheel, focus and reset converged
in both directions.
