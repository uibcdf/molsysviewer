---
summary: Compose repeatable multi-panel figures from frozen named views.
issue: MolI/molsysviewer#407
status: partial
opened: 2026-12-26
closed:
verification: measured
area: [figures, export]
guard: tests/test_publication_panels.py::test_named_panels_on_native_qt
normative:
blocked_by: []
supersedes: []
---

# Reproducible figure panels

**Approved for development.** Follow [Phase F](../pre_1_0_consolidation_plan.md#f-properties-and-publication-figures)
for the order, controls and acceptance criteria.

[F3](../pre_1_0_consolidation_plan.md#named-publication-panels-f3)
delivered Python composition from offline molecular views. Native Qt
rendered the pair and grid, and a substituted second session aborted the
proof. The [shared proofs](../development_data.md#december-27-named-publication-panels)
are ready for human review. Keep #407 open for F4 and F5, including the
portable inputs, renderer-specific coverage and regeneration tests.

## What
Allow authors to assemble labelled panels from views of a project, control size, background, shared scales and camera choices, and regenerate them offline.

## How
Extend the existing figure recipe and capture owners. Freeze the views, frame IDs, units, output settings and renderer for a consistent cut. Keep native capture available independently of the optional Cycles backend. Start with two panels, then test four and the failure of a late panel.

## Why
Side-by-side structures and interaction results often need manually assembled figures that lose the scientific settings behind each panel. Link to #10 and #26.
