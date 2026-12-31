---
summary: Preserve native range navigation when a notebook handles keyboard shortcuts
issue: MolI/molsysviewer#437
status: resolved
opened: 2026-12-31
closed: 2026-12-31
severity: medium
verification: reproduced
area: [jupyter, trajectory, keyboard]
guard: molsysviewer/js/tests/e2e/trajectory-plot.e2e.ts
normative:
blocked_by: []
supersedes: []
---

# Preserve native range navigation when a notebook handles keyboard shortcuts

The range had focus but JupyterLab cancelled ArrowRight before the browser generated input. Commit `78a1a98e` stops propagation of range keys locally and preserves the default action. The source and popup tests include a cancelling ancestor and a modified shortcut. Three live notebooks each received 102 native inputs in order.

The [December 31 study](../performance/movie_recovery_20261231.md)
records the inputs, timing, observed state and repeat procedure.
