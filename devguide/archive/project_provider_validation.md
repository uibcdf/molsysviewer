---
summary: MSVP calls project providers before validating the entire layout and all provider envelopes.
issue: MolI/molsysviewer#420
status: resolved
opened: 2026-12-27
closed: 2026-12-27
severity: high
verification: reproduced
area: [projects, addons]
guard: tests/test_viewer_project.py::test_project_validates_all_members_before_calling_providers
normative:
blocked_by: []
supersedes: []
---

# Project validation before provider callbacks · resolved

[Forgejo #420](https://git.uibcdf.org/MolI/molsysviewer/issues/420)
and the [MSVP contract](../../docs/content/developer/public_api.md).

## Reproduction

At `d499b807`, changing the second provider's data object to a list
and recomputing its digest allowed the first restore hook to run before
rejection. A blank collection title allowed both hooks to run. An absent
provider masked a missing input field. A standalone scene accepted JSON
`true` as version 1.

## Resolution and verification

The [archive reader](../../molsysviewer/_project_archive.py) checks the
layout, identities, member paths, digests and provider envelopes before
[recovery](../../molsysviewer/project.py) restores any member. All
members and Movie recipes must load before the first project restore
hook. The codec still validates its own scientific data. MolSysViewer
cannot undo external side effects of a provider that fails in that hook.

The [regression](../../tests/test_viewer_project.py) restores both
original titles in order, then rebuilds the archive with a valid digest
and one of seven invalid records. It requires an error, zero restore
calls and unchanged membership of the open collection. Valid data from
a missing or incompatible provider still survives resaving byte for byte.
The [G3 checks](../pre_1_0_consolidation_plan.md#provider-lifetime-and-project-validation-g3)
also cover Movie conflicts and session replacement.
