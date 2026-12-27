---
summary: A workspace selected before the first widget display does not open.
issue: MolI/molsysviewer#410
status: partial
opened: 2026-12-26
closed:
severity: medium
verification: reproduced
area: [addons, notebook]
guard: tests/test_panel_mode_request.py::test_initial_workspace_panel_follows_catalog_once_on_the_primary
normative: devguide/addon_panel_widget_contract.md
blocked_by: []
supersedes: []
---

# Initial add-on workspace

In [BindingMT receiving](https://git.uibcdf.org/MolI/bindingmt/issues/70)
the first saved 3PTB scene rendered without its table. Selecting the enabled
workspace again after display opened it. The transport discarded pre-ready
navigation and the snapshot only knew the last reported frontend state.

The branch for [#410](https://git.uibcdf.org/MolI/molsysviewer/issues/410)
delivers the pending destination and optional visibility once on the primary.
The regression failed on `e9d18615` and now checks catalog order, relative
selection, stale mounts and reconnects. The owner should verify that the five
rows open on first display and review the change before closing.
