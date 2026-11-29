---
summary: Notify add-ons after accepted changes to the molecular input of a View.
issue: MolI/molsysviewer#377
status: resolved
opened: 2026-11-28
closed: 2026-11-28
verification: reproduced
area: [addons, molecular-edits, regions, history]
guard: tests/test_coordinate_edits.py::test_molecular_changes_notify_the_view_through_load_edit_and_reset
normative: docs/content/developer/addons.md#drawing-results-derived-from-molecular-coordinates
blocked_by: []
supersedes: []
---

# Molecular change notifications for add-ons

[Forgejo #377](https://git.uibcdf.org/MolI/molsysviewer/issues/377) extends
the [derived-shape contract](derived_addon_shape_validity.md). A result may
own a region or simply remain inspectable in Python. Its molecular binding
can become stale even when the primary MolSys identity and the managed edit
status stay the same.

The experimental `view.on_molecular_change(callback)` and
`view.off_molecular_change(callback)` scope subscriptions to one live View.
Accepted coordinate and box edits deliver affected local structure indices.
A load, molecular reset or general edit delivers `None` for the whole input.
Load callbacks see the final load records and regions. Deferred managed edits
notify on successful synchronization. Rejection, frame navigation, scene-only
Undo/Redo and clearing an already empty View leave subscribers idle. A
subscriber can detach during a deferred edit. Closing the View releases the
callbacks and queued events. Reentrant edits deliver their notifications
after the current event has reached its remaining subscribers.

The implementation follows [PR #378](https://git.uibcdf.org/MolI/molsysviewer/pulls/378)
at `798e97fdaf9397255ae16968cef4dac4a0635f28`. Molecular replay suspends scene
history so a reconstructed representation cannot create a checkpoint with
stale add-on geometry. Add-ons can use `view.history.suspended()` when
retiring their own regions from the notified Python scene. The scientific
result remains their responsibility.

## OpenCASTp receiving

The Python receiver uses the 181L BinaryCIF and MolSysMT `853e9760`, with
OpenCASTp `dcf3228c9597351420cd6a3b58b7768f267d2e44` via its serial Python
backend. It reuses the documented 1,289-heavy-atom calculation. The selected
`opencastp:channel:1` has 50 lining atoms and 21 mouth faces. A same-frame
coordinate edit signals frame zero and invalidates the binding. The receiver
removes its lining region and rejects further scene actions on the stale
binding. It verifies the original volume and molecular geometry bytes.
An independent region and sphere remain. The rejected coordinate edit and
scene Undo/Redo leave the binding valid.

The first independent Chromium attempt exposed a second defect in
`Region.delete()`. It marked the handle inactive before calling `_send()`,
whose active-handle guard then suppressed `delete_region`. The Python
registry and new replay were correct, but the existing Mol* canvas still
drew the lining. The fix sends the delete while the handle is active.
The Python guard requires exactly one tagged delete. The coordinate-edits
browser guard uses native representation references to check that the
lining survives an unrelated frame edit and disappears after the bound
frame is edited.

Chromium 158.0.8127.36 with WebGL2 observed the corrected removal in the
existing canvas and in a controller rebuilt from the popup snapshot. The
independent region and sphere stayed visible. The coordinate-edits browser
guard passed, including its managed-edit and measurement checks. A scoped
source run passed 661 Python cases covering loading, history, notifications,
API contracts, sessions and reporting on `MolI_dev@3.14`. The independent
receiver used an adapter without a mounted panel. The original PR separately
reports 15 OpenCASTp add-on and reporting cases against its own revision.
