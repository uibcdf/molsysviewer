---
summary: Restore active selection through the public index-list route.
issue: MolI/molsysviewer#372
status: resolved
opened: 2026-11-25
closed: 2026-11-25
severity: low
verification: reproduced
area: [selection, sessions, api]
guard: tests/test_active_selection.py::test_active_selection_index_list_uses_the_same_route_after_session_restore
normative: docs/content/user/scene_management/selections.md
blocked_by: []
supersedes: []
---

# Explicit indices in active selection

The public `active_selection.set([0])` selects an atom in loaded-system index
space. Adding `syntax="Indices"` raised `ArgumentError` before `set()` ran.
Session restoration bypassed digestion and supplied the same spelling, so the
restored selection followed a different code path and rebuilt a different
internal recipe for the same atom list.

The public API takes the list directly. Its `syntax` keyword names a query
language supported by MolSysMT. Restoration uses the same numeric-list path
and preserves the order of the persisted indices. Portable scene and session
records keep the same representation. The Studio index-entry protocol retains
its own `Indices` mode.

The regression uses real dialanine. Before the correction, the restored recipe
carried `Indices` while the public call recorded `MolSysMT`. It now checks that
both paths produce the same recipe and preserve `[3, 0]` across a session round
trip. It also checks that rejection of the unsupported keyword value leaves the
selection intact.

The scoped Python selection passed 930 tests. Studio's existing selection
integration passed with Chromium and the real Python bridge. Installed
qualification remains part of the final candidate gate.

[Forgejo #372](https://git.uibcdf.org/MolI/molsysviewer/issues/372)
