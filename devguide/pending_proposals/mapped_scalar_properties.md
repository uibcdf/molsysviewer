---
summary: Inspect mapped scalar properties with explicit units and missing values.
issue: MolI/molsysviewer#408
status: open
opened: 2026-12-26
closed:
verification: inspected
area: [studio, representations]
guard:
normative:
blocked_by: []
supersedes: []
---

# Mapped scalar properties

**Approved for development.** Follow [Phase F](../pre_1_0_consolidation_plan.md#f-properties-and-publication-figures)
for the order, controls and acceptance criteria.

## What
Expose imported atom, group and residue properties through a common Studio workflow with a recoverable scale, legend and provenance.

## How
Reuse existing colouring and property paths. Require explicit mappings and distinguish missing from zero. Keep scientific calculation in its provider. Test an explicitly supplied confidence column, a dimensional series, alternate units, reordered atoms and a repeated chain ID.

## Why
Researchers should be able to compare the same scale across independent views and regenerate figures. Confidence cannot be inferred from an arbitrary B-factor column. Related to #32 and #26.
