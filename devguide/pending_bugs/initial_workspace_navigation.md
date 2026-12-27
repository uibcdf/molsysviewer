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
selection, stale mounts and reconnects.

In the private wheel at `7f5339cf`, five rows appeared but JupyterLab reported
an anywidget initialization error. The controller regression in
`addon-panel-lifecycle.test.ts` reproduced two navigation requests for the
entry widget and an unnecessary mount and unmount before a different panel.
The controller now resolves an explicit selection before requesting the widget.
The guard also covers unknown panels and changes within an active workspace.
The owner should review [the proposal](https://git.uibcdf.org/MolI/molsysviewer/pulls/412)
and check the first live display for both the rows and widget errors before closing.
