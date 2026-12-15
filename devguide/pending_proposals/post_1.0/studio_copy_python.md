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

Studio can copy the Whole representation, named scene styles, fixed focus
overlays, fixed and dynamic regions, labels and figure recipes.
[Forgejo #26](https://git.uibcdf.org/MolI/molsysviewer/issues/26) ·
[Expansion plan](../../pre_1_0_expansion_work_plan.md#sessions-and-figures)

## How
Each copy describes one accepted operation. The owning Python API supplies
the normalized values and quotes plain data. Named styles carry their
definition, omitting registry metadata and configuration paths. A user
preset still requires the same preset definition. Focus copies require
matching atom order and a free tag. The response goes to the requester.
The browser offers selected text if clipboard access fails.

Before extending coverage, specify the operation's owner, scope, units and
host requirements. Verify replay on a fresh view and keep credentials and
server-only paths out of snippets. Full scene recovery uses a saved session.

## Why
Studio and the API share native owners. Copying their accepted operations helps
notebook users reproduce visual choices and learn the public API. Each follow-up
needs to specify how its targets and parameters travel with the copied call.
