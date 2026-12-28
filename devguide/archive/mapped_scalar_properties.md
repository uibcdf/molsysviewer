---
summary: Inspect mapped scalar properties with explicit units and missing values.
issue: MolI/molsysviewer#408
status: resolved
opened: 2026-12-26
closed: 2026-12-27
verification: measured
area: [studio, representations]
guard: tests/test_jupyter_live_capture.py::test_live_scalar_scales_and_recovery
normative:
blocked_by: []
supersedes: []
---

# Mapped scalar properties

## Resolution

[F1](../pre_1_0_consolidation_plan.md#mapped-scalar-properties-f1)
delivers the Python operation on Whole and static regions. The
[layer contract](../scene_contracts.md#b6-layer-lifecycle) defines
ownership, remapping, removal and recovery. The [tests](../../tests/test_scalar_properties.py)
cover explicit scores, MolSysMT RMSF, repeated IDs, permutation,
invalid records and reopening MSV and MSVP.

[F2](../pre_1_0_consolidation_plan.md#scalar-scales-in-studio-f2) gives
both owners an editable range and a legend. The [live notebook guard](../../tests/_jupyter_scalar_properties.mjs)
uses named controls, checks actual RGB bytes and compares the original
and recovered data after an edit. It also checks three distinct RMSF
colours in nm and Å, measured zero, missing scores and energy units.
The [two-controller case](../../molsysviewer/js/tests/e2e/scene-contracts.e2e.ts)
guards against a second canvas changing the first canvas's colour map
and against a scale change leaving stale RGB bytes in Mol\*.

## What
Expose imported atom, group and residue properties through a common Studio workflow with a recoverable scale, legend and provenance.

## How
Reuse existing colouring and property paths. Require explicit mappings and distinguish missing from zero. Keep scientific calculation in its provider. Test an explicitly supplied confidence column, a dimensional series, alternate units, reordered atoms and a repeated chain ID.

## Why
Researchers should be able to compare the same scale across independent views and regenerate figures. Confidence cannot be inferred from an arbitrary B-factor column. Related to #32 and #26.
