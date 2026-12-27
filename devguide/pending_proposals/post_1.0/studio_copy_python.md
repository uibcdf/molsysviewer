---
summary: Evaluate copying equivalent Python code from Studio.
issue: uibcdf/molsysviewer#226
status: partial
opened: 2026-10-10
closed:
verification: measured
area: [studio, api]
guard: tests/test_state_focus_overlays.py::test_named_style_recipes_survive_history_and_reopening_without_a_registry
normative:
blocked_by: []
supersedes: []
---

## What

Studio copies individual operations from the accepted scene. The table
below records the [E1 scope](../../pre_1_0_consolidation_plan.md#e-reproducible-studio-and-interaction-analysis).
E2 covers comparisons, filters, figures and Movie across inputs.
[Forgejo #26](https://git.uibcdf.org/MolI/molsysviewer/issues/26) ·
[Expansion plan](../../pre_1_0_expansion_work_plan.md#sessions-and-figures)

## How
Use a live Python host, a loaded `view` with matching atom order, and
unused tags for new objects. Each request reads the current owner.

| Studio action | Python owner and scope |
| --- | --- |
| Whole representation | `view.whole.set_representation` includes the structural theme and parameters. A user preset still needs its definition. A named scene uses `view.styles.apply` with a literal `Style` and omits registry paths. |
| Whole atom colors | `view.whole.set_color` or a resolved RGB layer, independent of region overlays. F1 owns scalar provenance and units. |
| Active selection | `view.active_selection.set` and the picking level. Canvas picks preserve their portable descriptors. |
| Saved selection | `view.selections.add` or a saved pick. Copy fixed membership in loaded order, leaving the destination's active selection alone. A selection containing shapes or annotations needs its scene. |
| Focus overlay | `view.styles.focus` uses the overlay's own atoms, style, tag and visibility. |
| Region | `view.regions.add` for fixed membership. Dynamic regions carry the dependency graph and reevaluate on the target frame. |
| Label | `view.annotations.add` with atom anchors or coordinates in Å. The offset mode distinguishes world and screen units. |
| Measures editor | `view.measurements` creates distances, angles or dihedrals from the original picks and endpoint policy. Preserve representatives, layer tag, visual and object visibility. Recompute samples in Å or degrees from destination coordinates. |
| Viewport | `view.camera.set_snapshot` with the originating canvas's completed pose and projection. Save a session for both cameras in a comparison. |
| Export | `FigureSpec` and the live camera with `view.set_figure_spec`. The user supplies the molecular scene and output path. |

The [formatter](../../../molsysviewer/_private/python_snippets.py)
limits calls to known targets with detached literal arguments. Project
files hold scene data. Neither a supplied call target nor a Python string
in a project selects the operation to run. Use a minimal
`view.import_state(..., clear_first=False)` fragment for resolved values
that a constructor would have to infer again. Never include measurement
samples, canvas-local loci or an executable project payload.

The response goes to the requester. The browser offers selected text
if clipboard access fails. The [replay tests](../../../tests/test_studio_python_copy.py)
use fresh views and nonconsecutive frames. The [capture tests](../../../tests/test_studio_live_capture.py)
exercise stale telemetry, wrong origins and concurrent scene edits.

Before extending coverage, specify the operation's owner, scope, units and
host requirements. Verify replay on a fresh view and keep credentials and
server-only paths out of snippets. Full scene recovery uses a saved session.

## Why
Studio and the API share native owners. Copying their accepted operations helps
notebook users reproduce visual choices and learn the public API. Each follow-up
needs to specify how its targets and parameters travel with the copied call.
