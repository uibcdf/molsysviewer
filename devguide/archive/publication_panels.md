---
summary: Compose repeatable multi-panel figures from frozen named views.
issue: MolI/molsysviewer#407
status: resolved
opened: 2026-12-26
closed: 2026-12-27
verification: measured
area: [figures, export]
guard: tests/test_publication_replay.py
normative:
blocked_by: []
supersedes: []
---

# Reproducible figure panels

## Resolution

[Named panels](../pre_1_0_consolidation_plan.md#named-publication-panels-f3)
and [portable replay](../pre_1_0_consolidation_plan.md#portable-publication-figures-f4-and-f5)
let a Python author check coverage, compose two or four named views,
and move the proof with its full MSVs. See the
[cookbook](../../docs/content/user/cookbook/figure_export_workbench.md#comparing-named-views-at-print-size).

The [regression module](../../tests/test_publication_replay.py) moves
both ZIPs before starting a second process. A wrong camera can preserve
the labels and dimensions. The tests therefore compare the saved atom
maps and camera, project the nonconsecutive frame into the molecular
image and check missing colours inside the molecule. They reject changed
members and a consistently rehashed camera edit. A late source change
or empty structural cut must leave the destination unpublished.
See the [shared receipts](../development_data.md#december-27-portable-publication-figures)
for the optional Blender 4.5 CPU run. The plate uses synthetic scores.

## What
Allow authors to assemble labelled panels from views of a project, control size, background, shared scales and camera choices, and regenerate them offline.

## How
Extend the existing figure recipe and capture owners. Freeze the views, frame IDs, units, output settings and renderer for a consistent cut. Keep native capture available independently of the optional Cycles backend. Start with two panels, then test four and the failure of a late panel.

## Why
Side-by-side structures and interaction results often need manually assembled figures that lose the scientific settings behind each panel. Link to #10 and #26.
