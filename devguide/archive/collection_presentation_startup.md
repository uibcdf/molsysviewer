---
summary: Cold collection tabs can delay an AnyWidget presentation past its initialization deadline.
issue: MolI/molsysviewer#422
status: resolved
opened: 2026-12-27
closed: 2026-12-27
severity: high
verification: measured
area: [jupyter, presentation, lifecycle]
guard: tests/test_viewer_collection.py::test_independent_collection_tabs_in_jupyterlab
normative:
blocked_by: []
supersedes: []
---

# Starting a cold collection tab in JupyterLab

[Forgejo #422](https://git.uibcdf.org/MolI/molsysviewer/issues/422)
occurred twice on `8d3bba53` during the keyboard switch to the last
tab in the second collection. The first collection had an extra
output from `show(force=True)`. The user-visible operations completed
but the browser recorded an unhandled rejection from AnyWidget.
The [walkthrough](../../tests/_jupyter_viewer_collection.mjs) rejects
page errors even after a successful final project check.

## Measurements

Linux and Python 3.14.10 used JupyterLab 4.6.6, AnyWidget 0.11.0
and headless Chrome 159.0.8154.58. A temporary timing probe observed
model initialization and main-thread tasks without changing the
deadlines. The molecular widget initialized in 27 ms. The presentation
model started during a 1,928 ms task followed by a 337 ms task. Its
two-second timer fired after 2,312 ms. Module initialization finished
just after that timer.

A collection asks the widget manager for the presentation model and
mounts the molecular child directly. The manager can return the model
while AnyWidget is still loading its module. In this version AnyWidget
delivers subsequent state changes after model initialization.

## Guard

The [surface](../../molsysviewer/presentations.py) opens with
`collection_ready=False` and sends the transition in a separate update.
The [collection](../../molsysviewer/js/src/ui/collection-surface.ts)
waits for that transition before mounting the child. A warm model or
an older surface without the field proceeds immediately. Superseding
a switch, closing its output or reaching the existing draw deadline
aborts the wait and releases that output's listener.

The same probe then saw initialization complete in 15 ms **before**
a 2,195 ms task. The uninstrumented guard passed in 151.7 seconds.
Both collections retained their independent selections at frames 5
and 0 across redisplay. Five interrupted capture checks and provider
recovery passed, with no page errors or surviving owned processes.
These observations establish the order for this run.

The [Python test](../../tests/test_view_presentations.py) detects
sending readiness at open time. The [TypeScript tests](../../molsysviewer/js/tests/unit/collection-readiness.test.ts)
detect bypassing the wait, leaking a listener and accepting an already
aborted switch. Each of the four isolated changes failed its control.
Keep [JupyterLab retention](https://git.uibcdf.org/MolI/molsysviewer/issues/396)
and the [moving capture deadline](../pending_bugs/jupyter_moving_popup_capture_deadline.md)
separate.
