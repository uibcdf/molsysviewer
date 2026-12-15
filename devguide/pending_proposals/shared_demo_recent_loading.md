---
summary: Review the shared Load panel for demos and recent sources.
issue: uibcdf/molsysviewer#277
status: partial
opened: 2026-10-29
closed:
verification: measured
area: [standalone, studio, loading]
guard: tests/test_studio_loading.py::test_studio_demo_add_replace_append_and_pair_keep_exact_indices
normative:
blocked_by: []
supersedes: []
---

# Demos and recent sources in Studio

## Decision on 2026-12-14

The [pre-1.0 plan](../pre_1_0_expansion_work_plan.md#selection-and-navigation)
brought [Forgejo #29](https://git.uibcdf.org/MolI/molsysviewer/issues/29)
forward from its October deferral. Adopt both choices in the existing
[Load form](../architecture.md#studio-loading). Welcome and the empty
System card already lead there. A selector per source keeps the operation,
labels and scientific options visible in the same workflow. System keeps
its inspection role and Qt needs no separate menu.

**Demos.** Python provides the catalogue keys and resolves the selected key
through the MolSysMT registry. A demo can replace Whole, add an independent
system or append compatible structures. Selecting a demo only edits the
draft. Returning to file input restores the previous path.

**Recent sources.** Keep a maximum of five distinct successful paths or PDB
IDs in the live panel. Browse and typed paths refer to the Python host.
A reused source fills one row. It carries no prior label, atom selection,
structure order, pairing or operation. Exclude demos, URLs with a scheme
and `://`, multiline strings and inputs over 2048 characters. The panel
forgets the list on request, on confirmed Clear View or on disposal. Other
panels get no copy. This leaves molecular source provenance intact.
Persistent history would expose one session's paths to later users.

## Checks and remaining review

The [action tests](../../tests/test_studio_loading.py) check catalogue
identity, reject ambiguous inputs and compare coordinates at atoms 1 and 3
in frames 0, 8 and 3 after replacement, append and explicit pairing.
[Unit checks](../../molsysviewer/js/tests/unit/system-load-controls.test.ts)
cover option handling, history order and exclusions.
[Chromium](../../molsysviewer/js/tests/e2e/initial-welcome.e2e.ts) loaded
22, 62 and 22 atoms through the widget, canvas popup and detached Studio
against one Python session. The [composite workflow](../../molsysviewer/js/tests/e2e/composite-load.e2e.ts)
checked failed loads, keyboard clearing, draft preservation, compact layout,
paired addition and absence of loading in browser-only views.

A local Qt WebEngine 6.11.2 offscreen check replaced dialanine with the
pentalanine demo and then reloaded dialanine by path. Recalling and clearing
the path left 22 atoms and the draft intact. At the next visible desktop
review, check that a first-time user can find the selector and follow keyboard
focus when returning from a demo to a path in a compact window. The offscreen
check establishes functional behavior only.
