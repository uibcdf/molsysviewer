---
summary: Inspect mapped scalar properties with explicit units and missing values.
issue: MolI/molsysviewer#408
status: partial
opened: 2026-12-26
closed:
verification: measured
area: [studio, representations]
guard: tests/test_scalar_properties.py::test_residue_axis_units_missing_and_recovery
normative:
blocked_by: []
supersedes: []
---

# Mapped scalar properties

**Approved for development.** Follow [Phase F](../pre_1_0_consolidation_plan.md#f-properties-and-publication-figures)
for the order, controls and acceptance criteria.

## Development reception on 2026-12-27

[F1](../pre_1_0_consolidation_plan.md#mapped-scalar-properties-f1)
delivers the Python operation on Whole and static regions. The
[layer contract](../scene_contracts.md#b6-layer-lifecycle) defines
ownership, remapping, removal and recovery. The [tests](../../tests/test_scalar_properties.py)
cover explicit scores, MolSysMT RMSF, repeated IDs, permutation,
invalid records and reopening MSV and MSVP. Keep #408 open for F2.
Studio still needs the scale, accessible legend and missing-data key,
including a live check across edits, selections and recovery.

## What
Expose imported atom, group and residue properties through a common Studio workflow with a recoverable scale, legend and provenance.

## How
Reuse existing colouring and property paths. Require explicit mappings and distinguish missing from zero. Keep scientific calculation in its provider. Test an explicitly supplied confidence column, a dimensional series, alternate units, reordered atoms and a repeated chain ID.

## Why
Researchers should be able to compare the same scale across independent views and regenerate figures. Confidence cannot be inferred from an arbitrary B-factor column. Related to #32 and #26.
