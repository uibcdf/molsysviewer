---
summary: Failed add-on mounts leave subscriptions active and retired senders keep a closed view alive.
issue: MolI/molsysviewer#419
status: resolved
opened: 2026-12-27
closed: 2026-12-27
severity: high
verification: reproduced
area: [addons, lifecycle]
guard: tests/test_addon_panel_endpoints.py
normative:
blocked_by: []
supersedes: []
---

# Rollback of an add-on panel mount · resolved

[Forgejo #419](https://git.uibcdf.org/MolI/molsysviewer/issues/419)
and the [add-on contract](../../docs/content/developer/addons.md)
cover the Python host. Browser memory held by JupyterLab has separate
[tracking](https://git.uibcdf.org/MolI/molsysviewer/issues/396).

## Reproduction

At `d499b807`, a panel registered a frame callback and raised from
`on_mount`. Its unmount hook would have removed the callback. Both the
binding and one subscription remained. A retained `panel.send` kept a
different closed view reachable through garbage collection until the
sender was dropped. A resumed provider could also leave a subscription
active while suspended. An extra check caught the mount and first state
message reaching the transport before the failed hook returned.

## Resolution and verification

The [panel host](../../molsysviewer/viewer/_panel_lifecycle.py) queues
messages until the provider and context are ready. Each sender checks
weak references and the current mount. A failed first mount retires its
own panel. A failed resume suspends the provider again and keeps the
last accepted draft and its result. A failed rollback requires explicit
discard. Providers must implement their cleanup hooks.

The [endpoint tests](../../tests/test_addon_panel_endpoints.py) verify
the registry, messages, weak references and subscriptions alongside a
second endpoint. Three interrupted resumes keep the same prepared
result. A callback that redirects during mounting keeps its replacement.
The [failure tests](../../tests/test_view_close_failure.py) exercise
navigation, provider disable and popup closure. A subsequent view close
retries just the failed cleanup phase. The [G3 checks](../pre_1_0_consolidation_plan.md#provider-lifetime-and-project-validation-g3)
also cover a real IPython kernel and the Qt event loop.
