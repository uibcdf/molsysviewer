(User_Export_Session)=
# Saving a whole session

`save_session` writes the scene **and the system it was built on** to a single file, and
`load_session` reopens it — with nothing loaded first.

MolSysViewer 0.24.0 supports synchronous `save_session` and `load_session`.
The acknowledged live capture and explicit chemical-state examples below use
APIs added after 0.24.0.

```python
import molsysviewer as msv

view = msv.demo["dialanine"]
view.regions.add(atom_indices=[0, 1, 2], tag="site", representation="spacefill")

view.save_session("work.msv")
```

For an acknowledged live camera and structure, display `view` and use a later
notebook cell:

```{code-block} python
:caption: Jupyter cell with a connected, displayed view

await view.save_session_async("work-live.msv")
```

Studio Save uses the same capture service. It supports coherent moving scenes
with the current runtime and preserves existing files on capture refusal or
cancellation before writing. A hidden or unavailable canvas can time out;
return it to the foreground and retry. The five-second capture deadline does
not bound disk serialization. Synchronous `save_session` remains available to
scripts/headless callers and uses the scene's cached vantage point. See
{doc}`state` for live-capture and atomic-write semantics.

To reopen the session in a fresh kernel, pass the path you saved. Use
`work-live.msv` if you captured the live view.

```python
import molsysviewer as msv

view = msv.load_session("work.msv")
assert "site" in view.regions.tags()
```

A {doc}`state` document needs a compatible system. An MSV includes the
system, scene and view title. Older sessions without title metadata
still open.

When an older session encodes a missing atom name as text, MolSysViewer
checks the embedded system, its saved source records and any Movie
recipe before using the original names. Save a new copy to keep the
updated identities. Opening the original file leaves it unchanged.

## Opening a large session in Jupyter

In the development version, use `load_session_async` to keep the
notebook responsive while Python prepares the molecular data. For example,
reopen the file from the previous example in the same view and print each
stage as it starts.

```{code-block} python
:caption: Jupyter cell after saving work.msv

import asyncio

opening = asyncio.create_task(
    msv.load_session_async("work.msv", view=view, on_progress=lambda event: print(event["stage"]))
)
```

In another cell, run `view = await opening` to get the result. To cancel
during preparation, run `opening.cancel()` first. Awaiting a cancelled task
raises `asyncio.CancelledError`. Omit `view=view` to open a fresh view.

You can also choose **Cancel opening** in Studio while restoring an MSV
or preparing the first system or a replacement in **Load systems**.
Only the requesting panel can cancel its own operation. A new opening
in the same view supersedes the previous one. You can keep working with
the previous scene if the file fails validation. Some readers finish their
current operation before releasing memory. The final scene check and
installation run together, and the canvas draws afterwards.

(User_Export_Project)=
## Saving a collection as a project

Use a project when you want to reopen several views together. The MSVP
format in the development version saves the collection title, order,
active tab and individual scenes. Each molecular view carries its own
session. You can also include an empty view or a scene with only shapes.

```python
import molsysviewer as msv

view_A = msv.demo["dialanine"]
view_B = msv.demo["pentalanine"]
view_A.title = "Reference"
view_B.title = "Trajectory"
viewer = msv.Viewer(view_A, view_B, title="Peptides")
viewer.activate_view(view_B)
viewer.save_project("peptides.msvp")
assert not viewer.project_dirty
```

This records the Python state. To include a camera you just moved,
display the collection with `viewer.show()` and run this in a later cell.

```{code-block} python
:caption: Jupyter cell with a displayed collection

await viewer.save_project_async("peptides-live.msvp")
```

The live save requests a camera, structure and playback state for each
displayed member. Hidden members use their last known Python state.
The default capture timeout is 30 seconds. If capture fails or the
project changes during the save, the previous file stays intact.

Open a project in a fresh kernel with the same Python API.

```python
import molsysviewer as msv

reopened = msv.load_project("peptides.msvp")
assert reopened.active_view.title == "Trajectory"
assert [item.title for item in reopened.views] == ["Reference", "Trajectory"]
print(reopened.project_warnings)
reopened.show()
```

Each opening creates independent views. Open windows, pending jobs and
panel drafts stay in the original session. A provider can opt into
project storage. If its data cannot be restored, the reader reports it
in `project_warnings` and preserves the payload on resave.
Saving a single MSV leaves `viewer.project_dirty` unchanged.

Use `viewer.project_changes` to see which tabs changed since you saved.
The `collection` tuple reports changes to the project title, membership,
tab order or active view. Each entry in `views` gives the tab's `id`,
`title` and `changes`. Use the ID to tell identical titles apart.
Both tuples are empty after a successful save or load.

```python
view_B.movie.add_keyframe(0, structure_index=0)
view_B.movie.add_keyframe(500, structure_index=8)
for entry in viewer.project_changes["views"]:
    print(entry["title"], entry["changes"])
viewer.save_project("peptides-with-movie.msvp")
assert not viewer.project_dirty
```

MSVP also keeps editable version-1 Movie keyframes in each tab, including
empty and shape-only views. Reopening preserves the original timing and
interpolation. A project with these keyframes needs a reader that supports
the additional Movie files. Older readers reject the project.

The project tracks named interaction analyses even when you have hidden
them or never drawn them. Replacing an analysis under the same name can
change the project. You can still check `viewer.project_dirty` after an
edit invalidates a Movie. Update or clear the outdated Movie before
saving. A failed save preserves the previous project file.
### Saving before closing

In Jupyter, choose **Close tab** or **View actions** → **Close project**.
Review the list of affected tabs and choose **Save and close** to save
the entire collection before removing anything. Enter a new file name
such as `study-02.msvp` in the kernel's working directory. For a different
directory, cancel and use `await viewer.save_project_async(path)`.

In the standalone Qt window, use the close button or **Ctrl+W**. If the
project has changes, choose **Save** and pick a new `.msvp` file.

Both dialogs keep existing files. If the project changes during review,
a renderer disconnects during capture or the new file cannot be created,
the project stays open. Review the changes again before retrying.
MSVP omits open windows, unfinished panel drafts and data from add-ons
that do not support project storage.

Save explicitly before clearing notebook output, closing a browser or
stopping a kernel. These actions can bypass the dialogs. The Python
methods `viewer.remove_view(view)`, `view.close()` and `viewer.close()` also
run without a prompt. See {ref}`User_Viewer_Collections` for tab and popup
behaviour.

## When to use which

|  | {doc}`state` (`.json`) | session (`.msv`) |
| --- | --- | --- |
| carries the molecular system | no | **yes** |
| reopens on its own | no | **yes** |
| can reuse the scene with another system | with compatible atom identities or selection rules | reopens its saved system |
| size | small — your work, not the data | as large as the trajectory inside it |

Reach for a state document to move a scene *between* structures, or to keep something
small enough to commit next to a notebook. Use a session to reopen or share the
scene and molecular data together. To replace the system and scene in an existing
view, call `msv.load_session(path, view=view)`.

## What is in the file

A `.msv` is a zip containing:

```
manifest.json      what this file is, and what is inside it
state.json         scene document, with the captured vantage point when requested
structure.h5msm    the molecular system, in MolSysMT's own format
movie.json         the version-2 Movie recipe, if one is configured
```

It is an ordinary zip, so you can look inside one with any tool you already have.

H5MSM stores the molecular system with its loaded coordinate structures and
periodic boxes. With a compatible MolSysMT backend, it also preserves chemical
states and named interaction analyses. The writer uses the backend's default
H5MSM schema. The system's topological fingerprint lets the restored scene
check that its atom indices refer to the saved system.

(User_Export_Displayed_Chemical_State)=
## Keeping a displayed chemical state

For a system that already contains multiple chemical states, choose the state
to display by its MolSysMT index when opening the view.

```python
import molsysviewer as msv

with msv.demo["dialanine"] as view_A:
    view = msv.new_view(view_A.molsys, chemical_state=0)

view.chemical_state_index  # 0
view.save_session("pose.msv")
view.close()
with msv.load_session("pose.msv") as view:
    assert view.chemical_state_index == 0
```

The chosen state supplies the bonds, formal charges and chemical component
metadata across all loaded frames. Atom and frame selections use the usual
MolSysMT semantics. The view leaves the system's reference state and its
per-frame assignments intact. With the default `chemical_state="reference"`,
the view displays the system's reference state.

`load_session("pose.msv")` restores the state choice. A scene-only state file
does not carry that choice. To switch the projected chemistry, load the
system with `view.load(source, mode="replace", chemical_state=...)`.

## Named analyses and Movie recipes

Named analyses are saved even when you have not added an interaction
representation to the scene. Recovery preserves parallel observations,
occurrence indices, atom and structure maps, and the distinction between an
evaluated structure with no observations and an unevaluated structure.
Occurrence indices refer to that saved version of the analysis; they are not
global identifiers across later replacements or remapping. Saving or loading
the session does not recalculate the analyses. See
{doc}`../overlays/interactions` for their experimental contract and how to
import an analysis stored separately.

A session restores a version-2 [experimental Movie recipe](../movie/timeline.md#independent-tracks-experimental)
alongside the saved scene. You can evaluate the recipe after reopening the
session. The saved scene remains at the camera and structure captured by
`save_session` or `save_session_async`. A standalone MSV warns before
omitting a version-1 recipe. Save it separately with `view.movie.save(path)`
or keep the view and its editable recipe together in an MSVP project.

## Large sessions

Studio displays a size advisory when you choose MSV for a system whose
coordinates would occupy more than 256 MiB at float64 precision. Python
emits the same warning before writing the session. The estimate uses the atom
count and all loaded structures. The final compressed file size also depends
on how well the data compress and on the saved topology, analyses and scene.

MSV saves all loaded structures. To keep the trajectory in its existing file,
choose Scene state in Studio or use `view.save_state(path)` in Python.

## Experimental

The MolSysViewer session container is **experimental**. Sessions that display
the reference state use version 1. Sessions with an explicit state index use
version 2 and require a viewer that supports that version. The session version
is independent of the embedded H5MSM schema, which MolSysMT owns.
The session format may change before it is declared stable, and a future
MolSysViewer may refuse an old session rather than migrate it. `save_state` is
the stable one. Do not use a session as an archival format yet.
