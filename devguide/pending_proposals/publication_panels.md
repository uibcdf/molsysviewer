---
summary: Compose repeatable multi-panel figures from frozen named views.
issue: MolI/molsysviewer#407
status: open
opened: 2026-12-26
closed:
verification: inspected
area: [figures, export]
guard:
normative:
blocked_by: []
supersedes: []
---

# Reproducible figure panels

**Approved for development.** Follow [Phase F](../pre_1_0_consolidation_plan.md#f-properties-and-publication-figures)
for the order, controls and acceptance criteria.

## What
Allow authors to assemble labelled panels from views of a project, control size, background, shared scales and camera choices, and regenerate them offline.

## How
Extend the existing figure recipe and capture owners. Freeze the views, frame IDs, units, output settings and renderer for a consistent cut. Keep native capture available independently of the optional Cycles backend. Start with two panels, then test four and the failure of a late panel.

## Why
Side-by-side structures and interaction results often need manually assembled figures that lose the scientific settings behind each panel. Link to #10 and #26.
