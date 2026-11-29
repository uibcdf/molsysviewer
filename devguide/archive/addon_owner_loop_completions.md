---
summary: Deliver add-on worker completions on the View's owning event loop.
issue: MolI/molsysviewer#379
status: resolved
opened: 2026-11-28
closed: 2026-11-29
verification: reproduced
area: [addons, callbacks, jupyter, qt, lifecycle]
guard: tests/test_addon_owner_callbacks.py
normative: docs/content/developer/addons.md#delivering-worker-completions
blocked_by: []
supersedes: []
---

# Add-on worker completions on the owner loop

[Forgejo #379](https://git.uibcdf.org/MolI/molsysviewer/issues/379) follows
OpenCASTp's worker-based calculation. Its Qt desktop workbench uses an
ordinary Qt event loop. A worker must deliver a result on the View's owner
before creating scene objects or updating its panel.

The experimental `view.addons.manager.post_to_owner(callback)` queues one
synchronous, zero-argument callback. It returns `True` for accepted work.
Closing the View cancels pending deliveries, and posting to a closed owner
returns `False`. An open View without a supported host reports `RuntimeError`.
Enqueueing never takes the scientific scene lock. Dispatch starts in a
fresh context so a worker's temporary edit permissions and attribution scopes
cannot travel with it. The add-on owns the worker, the scientific result, the
failure handling and the current-binding check.

The AnyWidget connector reuses its bound Tornado or asyncio scheduler and
its cancellable callback registry. The native Qt connector uses a single-shot
invocation bound to the window's QObject, using the application's existing
Qt binding and event loop. Both connector close and Qt owner destruction
clear their pending callback payloads.

## Receiving

The focused probe passed four cases in `MolI_dev@3.14`. An existing asyncio
loop and an actual ipykernel 7.4.0 kernel each admit worker submissions while
the scene lock is held. They deliver the success and failed future on the
owner, keep the worker's context out of the callback and reject work after
close. The kernel asserts the interpreter and MolSysViewer import origin.

The PySide6 6.11.2 probe runs a native `QApplication` with `QWidget` windows
under the offscreen platform. The Qt loop lets the worker advance, applies
the successful completion to the owner View and delivers the failed future
on the same thread. A window closed before completion rejects the late post
and drops the queued one. Destroying a Qt owner also clears the callback
registry. This is scheduling and lifecycle evidence from sources.

The default command covers asyncio and the Qt loop where PySide6 is installed.
Set `MOLSYSVIEWER_OWNER_KERNEL_TEST=1` for the independent actual-kernel case.
The first confined attempt could not bind its private IPC socket. The full
four-case run passed in an isolated 2-CPU, 3-GiB scope, with no swap allowance.

The wider source run using the ordinary `not qt_runtime` selection passed
648 tests. It retains one skip for the missing legacy MolSysMT entry point
and four deselected experimental Qt runtime cases. The earlier wider attempt
included a graphics smoke that aborted at `QWebEngineProfile` construction,
before a `QtViewChannel` existed. A bare Qt process constructed that profile
successfully. The graphics attempt remains an incomplete observation in the
separate experimental Qt lane.
