---
summary: A workspace selected before the first widget display does not open.
issue: MolI/molsysviewer#410
status: resolved
opened: 2026-12-26
closed: 2026-12-26
severity: medium
verification: reproduced
area: [addons, notebook]
guard: tests/test_panel_mode_request.py::test_initial_workspace_panel_follows_catalog_once_on_the_primary
normative: devguide/addon_panel_widget_contract.md
blocked_by: []
supersedes: []
---

# Initial add-on workspace · resolved

[Forgejo #410](https://git.uibcdf.org/MolI/molsysviewer/issues/410) · [PR #412](https://git.uibcdf.org/MolI/molsysviewer/pulls/412) · [Integration #413](https://git.uibcdf.org/MolI/molsysviewer/issues/413)

## What

The first display of a saved 3PTB study previously lost its workspace.
The first fix could request the same widget twice. See the [initial
trace](https://git.uibcdf.org/MolI/bindingmt/src/commit/4bcdfd642b80b3f917153f496e4558cd59d5c76b/devguide/validation/data/candidate_2026-12-26/README.md#private-viewer-wheels).
That trace does not establish the cause of a separate intermittent
anywidget error.

## How

Call `bmt.view("3ptb-reordered.h5bdm")` in a fresh notebook. Display
`view.widget` and count the navigation and mount messages before the next
cell. Merely counting rows misses the duplicate request.

## Why

The initial transport had no ready endpoint and discarded the destination.
After delivery was added, entering a workspace chose its default panel
before the explicit one. Both requests could outlive widget creation.

## Resolution

The primary sends one pending destination after the catalog. Relative
panel selection and subsequent collapse survive. Reconnects, popup
bootstrap and exports do not replay the command. The controller resolves
the requested panel before mounting. The Python guard checks order,
ownership and single delivery. The five explicit navigation cases in
`molsysviewer/js/tests/unit/addon-panel-lifecycle.test.ts` count the
requests including entry, secondary and unknown panels.

In the [integrated JupyterLab run](../development_data.md#december-26-bindingmt-notebook-receiving)
one request and one mount produced five rows with rank 1 at position 4
and frame 0 before cell two. There were no page errors.
