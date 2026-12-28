(User_Viewer_Studio)=
# Studio and add-ons

Use Studio to organize your molecular scene and inspect the objects you have
created. Open it with the canvas panel button or **Open Studio…** in the
{doc}`context_menu`.

The dedicated **Load** section, **Clear View** and the Studio Movie editor
were added after MolSysViewer 0.24.0. See {doc}`../introduction/installation`
to check which version your kernel is running.

Studio is the core visualization and exploration workspace. Supported visual
requests can include a scientific calculation, such as displaying hydrogen
bonds. Additional molecular preparation, editing and general analysis tools
belong to scientific add-on interfaces. See {doc}`../introduction/what` for
the boundary and {doc}`../introduction/addons` for current availability. The
experimental MolSysMT tools add-on is available in compatible source checkouts.

## Choosing a section

The sidebar contains the native tools. In a narrow card, a **Studio section**
selector replaces the sidebar so the editor retains room for its controls.
Switching sections keeps the current scene and selection.

| Section | Use it to |
| --- | --- |
| Load | Load sources into the view, replace the loaded system or clear the view. |
| System | Inspect molecular organization and select atoms, groups or chains. |
| Selections | Inspect, save and reuse atom selections. |
| Whole | Change the base representation of the complete system. |
| Regions | Create atom subsets and manage their representations and visibility. |
| Measures | Create and inspect distances, angles and dihedrals. |
| Annotations | Add text anchored to atoms or coordinates. |
| Interactions | Calculate, load, display and inspect experimental interaction analyses. |
| Shapes | Create and manage geometric objects. |
| Layers | Group scene objects and control their visibility together. |
| Viewport | Compare trajectory frames and adjust the camera, background, lighting and clipping sections. |
| Movie | Author, preview and export an experimental Movie in a compatible live view. |
| Export | Download PNG/HTML, inspect a completed Cycles image, and save or restore work. |
| Settings | Configure automatic hiding and the reveal area of canvas controls. |

Regions distinguish **Hide/Show** from **Enable/Disable**. A hidden enabled region
retains ownership of its atoms in Whole. Disabling it releases that ownership,
so those atoms can appear in Whole again. Independent representations keep their
own visibility; see {doc}`../scene_management/regions`.

## Choosing the canvas picking level

In **Selections**, use **Canvas picking level** to choose what your next
click selects. You can also right-click the canvas and open **Picking level**.
The current selection stays in place when you switch levels. Each view saves
its choice in the MSV file.

| Level | What a click on a molecular representation selects |
| --- | --- |
| Group (default) | One molecular group, such as an amino acid or a water molecule. |
| Atom | One resolved atom. The pointed atom is highlighted before you click. Hover over a cartoon residue to reveal its atoms temporarily in ball-and-stick. |
| Chain | All atoms assigned to the same chain in the loaded system. |
| Entity | All atoms assigned to the same entity, which can span several chains. |

Chain and Entity are available in development builds after 0.26.0. Try
both on the bundled TcTIM dimer. Click the protein to select one monomer
in Chain mode or both monomers in Entity mode. The water belongs to a
separate entity.

```python
import molsysviewer as msv

view = msv.demo["1TCD"]
view.active_selection.set_picking_level("entity")
view
```

After a click, inspect `view.active_selection.atom_indices` and
`view.active_selection.chain_indices`. A pick with missing or ambiguous
chain or entity membership leaves the selection unchanged. Explicit Python
selections and measurement endpoints keep their own atom choices.

## Selecting a stretch of residues

In development builds after 0.26.0, open **Studio → System**. Drag from
one residue to another in the same chain. The outline previews the range
in either direction. Release on the last residue to replace the selection,
or hold **Shift** when starting the drag to add the range. Overlapping
residues stay selected. Press **Esc** before releasing to cancel.

In systems without assigned chains, such as the pentalanine demo, keep
the range within one molecule and component.

You can also click the first residue, then **Shift + Alt + click** the
last. A single **Shift + click** toggles just that residue. To inspect the
result in Python, read `view.active_selection.atom_indices`.

An **R** marks a group containing atoms of a visible, enabled region.
An **M** marks a group contributing atoms to a visible measurement with
intact endpoints. For example, **2R** means two regions touch the group.
Hover over the row for their names. The marks describe membership, even
if only one atom in the group participates. Clicking the row still selects
the group.

## Copying a figure or representation to Python

**Export → Copy Python** copies the figure preset, scale, background,
lighting, structure index and camera from the canvas that opened Studio. Keep that canvas
open until the copy completes. If Studio cannot confirm the view, or if the
scene changes during capture, let the view settle and try again.

To reproduce both a molecular style and a figure, open the same starting
scene in a notebook as `view`. Run the fragment from **Whole** first, then
the fragment from **Export**. Pass its `spec` to
`view.export.figure(..., figure_spec=spec)`. Prepare the same annotations
and sections in the starting scene. Save a session to carry them together.
If a comparison is open, the fragment also restores it. Close the comparison
before exporting a single image.

Choose a representation or preset in **Studio →
Whole**, then click **Copy Python** in the **Representation** card. Paste the
call into a notebook with a loaded `view` to apply the same base representation
and its parameters, including opacity, quality and the color theme. For a named
user preset, load the same preset definitions before running the call in a
fresh kernel.

When **Whole** shows a scene style name, the fragment calls
`view.styles.apply` with a `Style` containing the accepted settings. You can
replay it without loading the original project’s style registry. Editing the
representation directly clears the name and switches the copied call back to
`view.whole.set_representation`.

Choosing **Uniform** replaces the previous structural color scheme. The
picker shows the accepted color after you reopen the session. Choosing a
named scheme replaces that uniform color. Atom color layers are separate.
When you have painted a base atom layer, use **Copy Python** beside
**Atom colors** to reproduce its RGB values. This keeps the colors under
region overlays. Keep the original scalar values, units and palette if
you want to recalculate the colors for a different system.

To reproduce a highlight, select atoms in **Studio → Selections**, choose a
**Focus style** and click **Apply focus style**. Click **Copy Python** beside
the overlay you want. You can change or clear the selection first. The
`view.styles.focus` call uses the overlay’s own atom indices and tag. Run it in
a fresh `view` with the same atom order. It leaves the destination selection
and base representation in place. Use `view.styles.clear_focus` with the
copied tag to remove the highlight.

## Copying selections, measurements and the camera

Use **Copy Python** in a live Studio panel to repeat one choice in a
notebook. Open the same system as `view`, with the same atom order and
coordinate frames. Review the text before running it. If your browser
blocks the clipboard, Studio selects the text for you to copy manually.

| Where to copy | What you get |
| --- | --- |
| **Selections → Active selection** | The selected atoms in order and the picking level for future clicks. |
| **Selections → Saved selections** | The chosen tag and its current atoms. The active selection stays in place. |
| **Measures → Edit** | One distance, angle or dihedral, including its endpoints, policy, style, layer and visibility. MolSysViewer recalculates values from the destination coordinates. |
| **Viewport** with one camera | The position, target, orientation, projection and other camera settings from the canvas that opened Studio. The trajectory stays on its current frame. |

Use a free tag for a new selection or measurement. The copy preserves
the atoms matched by a query at the time of copying. To evaluate the
query again, keep its expression. Some fragments use
`view.import_state(..., clear_first=False)` to keep a specific group
pick or representative atom even if your preferences have changed.

Keep the canvas open until the camera copy finishes. For a selection
containing shapes or annotations, or the complete molecular scene,
[save a session](#saving-and-restoring-work).

In **Studio → Regions**, open a region’s **Style** controls and click
**Copy Python**. Run the fragment in a fresh `view` loaded with the same
molecular system. The fragment recreates the region’s tag, selection,
representation and parameters, along with its visibility and enabled state.
An inheriting region follows **Whole** in the destination view.

A fixed region uses its stored atom indices. A dynamic region uses its
selection recipe and includes the region recipes it depends on. The viewer
evaluates that recipe on the destination frame and follows later frame
changes. Run a dynamic fragment in a fresh view because importing scene
state resets Undo and Redo.

## Replaying comparisons, interaction filters, figures and Movie

To repeat one of these operations in another notebook, load the same
input as `view`. Keep the same atom selection, structure indices in the
same order and chemical state. For example, loading structures
`[0, 8, 3]` makes local index 2 refer to source structure 3. The fragment
checks the molecular data and the index maps before applying the operation.
Your copy of the input can live in a different directory.

| Where to use **Copy Python** | What to prepare and what the fragment restores |
| --- | --- |
| **Viewport** during a comparison | Load the primary system. The copy includes the structure index, both viewpoints or their synchronization, picking level and explicit atom pairs. A reference from another tab travels as a frozen structure, including its coordinates in Å and its title. Review these data before sharing. |
| **Interactions → Saved sets** | Load the same named analysis and leave the set tag free. The fragment checks the analysis contents, then creates the set with its saved filter, style and visibility. The destination controls layer visibility. Copying or running the fragment performs no new calculation. |
| **Export** | Prepare your molecular style first. The fragment sets the captured structure, viewpoint and figure settings. You choose the output file. |
| **Movie → Timeline** | Start with the same baseline scene and an empty timeline. The copy restores the accepted plan with time in ms and camera distances in Å. It leaves playback stopped. Review legacy visibility targets in Python before migrating them. |

After running the fragment, inspect `replay["maps"]`, `replay["units"]`
and `replay["software"]` to see the recorded inputs and versions.
If Studio reports that a filter or Movie changed, check the saved settings
and copy again. Edits still in the form are excluded.

## Copying a label to Python

In the development viewer, open **Studio → Annotations**, click **Edit** on a
label, then click **Copy Python**. The call recreates the edited text, anchor,
style, offset, leader line, layer membership and requested visibility. Atom
anchors use the stored indices on the same molecular system. Coordinate
anchors carry explicit length units and can be recreated in an empty view.
Reattach a label with a broken anchor before copying it.

## Loading a system

Open **Studio → Load**. To try a built-in example, open **Demos and recent
sources…** and choose **Demo · pentalanine**. Review the options, then choose
**Load system**. Choosing a demo only edits the form. Select **File path or
PDB ID** to return to the path you were editing.

You can also type a path or PDB ID, or use **Browse…** to fill the source
field. Press **Enter** in that field to submit. In remote Jupyter sessions,
files must be accessible to the machine running Python. Choosing **Demo ·
1TCD** uses the MolSysMT example even though typing `1TCD` requests a PDB ID.

Each Load panel remembers up to five distinct paths or PDB IDs from successful
loads while the panel exists. Selecting a recent source fills one field and
keeps the current options. Other windows start with their own empty list.
**Clear recent sources** forgets the list and keeps the draft and loaded system.

Use **Add source** to enter more than one file or identifier:

- **Independent systems: one per source** combines the sources into Whole and
  creates a region for each. Coordinates stay in their original reference frames.
- **Complementary files: one system** reads the files together, for example a
  topology and its trajectory. Set atom and structure options on the first source.

Use **Independent systems** when combining a demo with other sources.
Each demo already supplies a complete system.

By default, each source uses all atoms and its first structure. Open its
**Options** to select atoms or structures. Enter `all` for the complete
trajectory or an ordered zero-based list such as `0, 8, 3`.

With a system already loaded, **Add to Whole** combines the new system with
the current one. **Replace Whole** loads a new system in its place.
**Append structures** adds coordinates to the current system and requires
compatible atom identity and order. For independent trajectories, pair
structures explicitly in their listed order. Their selected structure counts
and times must match, and the current Whole retains its box when adding to it.
Use **Inspect system** after loading to open **System**.

## Clearing the view

In **Studio → Load**, choose **Clear View…** to start with an empty view.
Confirming removes the system, scene and Undo/Redo history. It also clears
the draft and recent sources in that Load panel so you can load another system in the
same view. Choose **Cancel** or press **Esc** to keep your work.

Use **Reset Camera** in the canvas context menu or **Studio → Viewport**
to reframe the current scene.

## Comparing trajectory frames

With at least two structures loaded, choose **Studio → Viewport → Compare
frames** in the development viewer. The two zero-based structure controls
address frames of the same loaded trajectory. The left side follows playback
and shows the managed scene, including regions and overlays. The right side
applies the base representations and colors from **Whole** to the reference
structure. The base style, custom atom colors and **Whole** visibility update
in both views.

Keep **Synchronize cameras** enabled to move both viewpoints together. Turn
it off to move either camera independently. Click an atom in either view to
update the shared molecular selection. Use **Close comparison** to return to
the full-width scene at the current left structure.

Use `view.set_trajectory_comparison(8)` in Python to compare with loaded
structure 8, or pass `None` to close the comparison. Pass `sync_cameras=False`
to start with independent cameras. An MSV saved through Studio or
`await view.save_session_async(...)` restores both frames, the sync setting
and the camera of each view. Synchronous `view.save_session(...)` uses the
latest camera snapshots received by Python. When a file contains just one
camera, the reference view starts at that saved viewpoint.
During an edit with a structure map, the right view follows the retained
reference frame. Removing that frame returns the viewer to one viewport.

### Comparing two independent systems

To keep one structure in view while you explore another system, open
**Studio → Viewport → Compare with…** in the active tab of a notebook
collection. Choose a **Reference tab** by its position and title. Only
other tabs with a loaded system appear. The structure number starts at
zero and defaults to the structure displayed in that tab.

Choose **Use frozen copy** to put that structure on the right. The source
tab keeps its current structure. You can edit, rename or close it without
changing the copy. The label records the tab position and title at the
time of copying. If you change the source while the list is open, choose
**Refresh tabs** and check your selection again. The current comparison
stays in place until a new copy succeeds.

If floating Studio covers the center of the right pane, it folds away
after copying. Reopen **Viewport** to adjust the comparison, or dock
Studio to keep both panes visible as you work.

The copy starts with independent cameras and no atom pairs. A pick on the
right highlights the reference locally. To link picks, open **Edit reference**
and paste two columns into **Atom pairs**. Use the loaded left atom index
first and the reference index second. Both start at zero. Enter one pair
per line, separated by a space, tab or comma. For example, if atom 17 on
the left corresponds to atom 4 on the right, enter `17 4`.

Choose **Right representation** and **Apply reference**. Use **Whole** to
change the left side. Expand the pair count to inspect the unmatched
indices on both sides. Each index can appear only once in its column.
If two rows share an index, Studio identifies the conflict and keeps
your previous comparison. To unlink every pair, clear the field and apply.
Changing the comparison elsewhere discards the open draft.

**Synchronize cameras** shares the viewpoint. A translated structure
keeps its translation. If you need an alignment, fit a separate copy
with a scientific provider such as MolSysMT before comparing it.

Call `set_structure_comparison` from Python to display a single structure
from a second molecular system in the right pane. Its coordinates, topology
and base representation are independent. Studio shows the reference name and
source structure index, lets you synchronize the cameras and closes the
comparison when you return to a single view.

To see how selection works across the two systems, start with the TcTIM
view above. Extract chain B in ascending atom order. Each atom in the
extracted chain has a new index starting at zero. The pairs below preserve
its position in the full dimer.

```python
import molsysmt as msm

chain_b = sorted(int(i) for i in msm.select(view.molsys, selection="chain_index == 1"))
reference_molsys = view.molsys.extract(atom_indices=chain_b)
view.set_structure_comparison(
    reference_molsys,
    structure_index=0,
    label="TcTIM chain B",
    representation="cartoon",
    reference_atom_pairs=[(source, local) for local, source in enumerate(chain_b)],
    sync_cameras=True,
)
```

With **Entity** selected, click the protein on the left. Both monomers
belong to the selection. Only chain B has partners on the right.

To inspect individual atoms, switch the right side to spacefill and
move its camera independently. You can keep the existing pairs or
replace them with a subset. Here only the first ten atoms of the
extracted chain remain linked.

```python
view.update_structure_comparison(representation="spacefill", sync_cameras=False)
view.update_structure_comparison(
    reference_atom_pairs=[(source, local) for local, source in enumerate(chain_b[:10])]
)
```

Each pair gives a loaded primary atom index and an atom index in the supplied
reference. Use a verified, one-to-one correspondence. Clicking an unmatched
reference atom highlights it locally and reports that it has no mapped
partner. A primary selection highlights only its mapped atoms on the right.
If you reorder the extracted atoms, use the recorded permutation to
update the pairs. The order of the original selection then differs
from the order on the right. Pass `reference_atom_pairs=[]` to unlink
all picks while keeping the reference.

### Keeping and sharing a comparison

Save the comparison before closing its primary view. In Jupyter, use
`await view.save_session_async("pair.msv")` for one view or
`await viewer.save_project_async("study.msvp")` for the whole collection.
Both capture the live cameras. A project can reopen the frozen reference
even if its source tab has closed or an optional add-on is unavailable.
Unmatched highlights on the right are local to the current canvas.

Reopen with `msv.load_session("pair.msv")` or `msv.load_project("study.msvp")`.
For a portable copy, call `view.export.html("pair.html")` on the restored
view. The file contains the recorded cameras, reference coordinates and
atom pairs. Readers can move the cameras, pick atoms and inspect coverage
offline. Editing the pairs requires a live Python session. HTML exported
directly from a running view uses the latest camera readings available
to Python.

When you extract a subset with `view.extract(...)`, the left indices
follow the actual order of the extracted atoms. The right indices stay
fixed. For an edit with `view.apply_system_edit(..., atom_index_map=...)`,
supply the old-to-new indices of the retained primary atoms. Pairs for
removed atoms disappear. Changing the primary atom axis without a map
closes the comparison.

PNG, single-panel figures and Movie exports require one viewport. Choose
**Close comparison** or call `view.set_trajectory_comparison(None)` before
exporting the primary view. For Movie, also use a single-viewport baseline.

## Organizing saved objects

Search each saved list by name and its displayed metadata. Searching only
filters the list; it does not hide atoms or change the molecular selection.
Open **Manage marked items** to mark individual rows or all matches. Marks
are independent of atom selections and remain when you change the search.
**Show marked**, **Hide marked** and **Delete marked** act on all marked rows,
including those hidden by the search. Deletion lists the target names and asks
for confirmation. Use **Undo** to restore the whole batch with one action.
Deleting interaction sets keeps their stored scientific analyses; ungrouping
layers keeps their members.

To remove stored scientific data, use **Delete analysis** under Interactions.
Studio asks you to confirm the named analysis: this deletion cannot be undone
and clears all scene Undo/Redo history. Remove its visual sets first if it is
still referenced. **Cancel** keeps the analysis and history.

When creating or saving an object, Studio keeps the form until
Python confirms success. If creation fails, the error appears beside the form
and you can correct the retained draft. A new layer and its initial members
are created together and can be undone in one step. Coordinate annotations
require a number for each coordinate in nm; enter `0` explicitly when needed.
Replacing a saved selection or region is one undoable operation. If replacement
fails, the previous object is kept. Add-ons module registration also keeps its
name on failure so you can correct it and retry.

Creation sections are collapsed when saved objects already exist. Open the
**New …** heading to create another object. Studio keeps the disclosure state,
creation values and secondary text drafts while you change sections or navigate
structures. Cancelling an editor or deleting its target discards that draft.
Optional annotation offsets and leader lines are in **Advanced options**.

## Creating shapes

Stage the required selections before creating a shape. An anchored sphere
follows its atoms through the trajectory. Links and displacement arrows use
the geometric centers of the staged selections in the visible structure;
the resulting geometry is fixed and does not follow later structures.
Coordinates and radii in the form use nm; arrow radius scale is dimensionless.
Studio preserves the shape name and anchors if Python rejects creation and
shows the reason in the form.

Advanced shape entries provide Python examples for supplied geometry with
explicit units. Ring geometry draws centers, normals and radii you supply;
it does not detect aromaticity. Use Interactions for computed contacts.

## Calculating and displaying interactions

Saved sets remain visible while **New interaction set** is collapsed. Open it
to calculate an analysis, use a stored analysis or load one from an H5MSM file.
The file path is resolved in the Python session.

Choose **Calculate atoms** and **Calculate structures** before submitting.
`current` evaluates the visible structure, `all` evaluates all loaded structures,
and a list such as `0,2,5` evaluates only those indices. Choosing staged A or A/B
opens the selection controls. Display filters limit what is drawn; they do not
extend the calculation. Inspect reports the visible structure's observations
and distances with their units. Scientific metadata is available in a separate
disclosure. See {doc}`../overlays/interactions` for the experimental contract.

Open **Contact persistence** to sort the current structure's observations.
Choose an ID to select its atoms, find the residue pair in the matrix
and follow its counts across structures. You can also start from
**Inspect This Interaction…** on a canvas link.

Choose **Compare interfaces** to compare the saved set with a second
set in this view or another notebook tab. Enter the group correspondence
and optional weights, then download the CSV or JSON report. The
[TcTIM example](../overlays/interactions.md#comparing-two-interfaces)
shows how to check the same pairs after reopening a session.

Core Interactions uses MolSysMT directly. Use the **Add-ons** button in the
Studio header to manage optional scientific tools and open their workspaces.

## Moving the card and using the keyboard

Drag the header to move a floating card and resize its lower corner. Background
lock, minimize/restore and dock/float retain its floating bounds, with clamping
when the canvas becomes smaller. In a narrow Add-ons card, an **Addon workspace**
selector replaces its sidebar too.

Use Tab to move through native controls. Buttons support Enter and Space;
checkboxes support Space, and disclosure headings support Enter or Space.
Focused controls have a visible outline.

## Downloading a view

Export shows PNG dimensions from the actual canvas drawing buffer and selected
scale. Choose the light or dark preset and whether the background is transparent.
**Download PNG Image** saves the image in your browser.
Check the downloaded image before using it in a figure. It includes 3D
editing aids such as the section disc. A legend over the interactive
canvas is outside this PNG.
If you notice a wrong setting while the image renders, choose **Cancel PNG**.
Wait until the download button becomes available again before retrying.
In a detached Studio, the image comes from the canvas that opened the panel.
Keep that canvas open until the download starts.

For more depth around a pocket, open **Export → Lighting** and choose
**Progressive (SSGI)**. This changes the PNG only. Studio starts with
64 iterations and **Denoise** on. For a quick check, try 4 iterations at
1×. Expect some grain. Increase the iterations for a cleaner image and
watch the counter while it renders. Compare against **Standard** at the
same size and camera before interpreting shadows near a cut.

Save the session or use **Copy Python** to keep the choice. A downloaded
HTML view can use its saved lighting. Change it in a live Python session.
If your device cannot run SSGI, choose **Standard** to download an
ordinary PNG. See the [lighting example](../cookbook/figure_export_workbench.md#try-progressive-lighting-in-python)
to inspect the settings recorded in the PNG.

**Download HTML View** downloads a self-contained browser view from the live
Python session. It does not create a file on the Python host. Camera navigation
works in the exported view; scene editing requires a live Python session. This
requirement appears beside unavailable creation actions; their drafts remain
available and do not get stuck waiting for Python.
This HTML view is distinct from the experimental standalone Qt host. Use the Python
export API when you want to save to a path in the Python environment.

(User_Studio_Cycles_Still)=
## Inspecting a completed Cycles still

Use the Mol* canvas to explore and frame a scene. After rendering its
frozen project with Cycles, pass the completed PNG and its producer
receipt from Python with
`view.export.show_cycles_still(filename, observation=receipt)`.
Open **Studio → Export → Cycles still** to see the recorded device,
dimensions and captured camera. The still stays on that camera while
you continue to navigate in Mol*. You can download the original PNG
or dismiss the result.

### Preparing a structural still in Jupyter

Use the current molecular canvas to prepare an editable Blender project
and render its still in one step. Configure an unused ZIP path with
`view.export.configure_live_cycles_still("structure.zip")`. Pass the path
to Blender 4.5 LTS as `blender_executable` if needed. Pause playback, choose a
perspective camera and use **Render with Cycles** under **Studio → Export**.
MolSysViewer checks the Blender version and Cycles availability before
requesting the scene from the notebook canvas.

The ZIP contains `scene.blend`, `scene.msv`, `still.png` and `render.json`.
Open the extracted `scene.blend` to edit the geometry, camera and
lighting. The project uses a Cycles lighting rig. Molecular geometry and
structural sections come from the displayed frame. The active atom
selection is recorded in the receipt and the session. Use a scene with
static regions whose native meshes fit within 12 MiB. Use the other
MolSysViewer export routes for measurements, overlays, shapes, local
transparency or comparison canvases. Local transparency includes the masks
Mol* uses for some overlapping region representations.
Reopen `scene.msv` to recover the captured MolSysViewer scene and
`scene.blend` to work on the editable Blender project. Keep the original
ZIP when you need the recorded hashes and the PNG from the same capture.

### Rendering a prepared still

For a prepared 181L or TcTIM project in a development installation,
open its matching `.msv` session and call
`view.export.configure_cycles_still()` with the trusted Blender project
and `session_path`. Pause playback at the prepared structure and use
**Render with Cycles** under the same Export card to capture the current
perspective camera and render in Blender 4.5 LTS. CPU is the default.
Pass an NVIDIA device UUID as `gpu_uuid`
to request OptiX. The render card supports cancellation and retains the
previous completed PNG until a new render succeeds.

In Jupyter, display the `widget` of the pane returned by
`view.export.open_linked_cycles_preview()`. It follows the settled Mol*
camera and structural sections on CPU. Pin a verified preview to keep
that recipe while you continue to explore.

## Saving and restoring work

In **Export → Save and restore work**, choose **Scene state · JSON** or
**Session · MSV · experimental**, then enter a **Path in Python session**.
These paths belong to the machine running Python. Relative paths use Python's
working directory; `~/review.json` refers to that machine's home directory.
This workflow does not upload a file from your browser or download one to it.

A {doc}`scene state <../export/state>` JSON saves objects, settings, camera,
structure index and configured PNG options. Load the matching system first to
restore it. To reopen a scene with its molecular system, loaded structures and
named analyses, use an {doc}`experimental MSV session <../export/session>`.
Keep a separate molecular archive for long-term storage.

**Save file** refuses to replace an existing file unless you select
**Allow overwriting an existing file**. **Restore file…** shows a confirmation:
restoring replaces the current scene and clears Undo/Redo; restoring a session
also replaces the molecular system. Save current work first to keep a way back.
A failed operation keeps the path and reports the error beside the controls.
Saving and restoring work requires a live Python session.

Folded **Examples and tips** in loading, Interactions, Shapes and work-file
controls explain common inputs, structure coverage and units without filling
the ordinary editor with extra controls. Annotation **Focus** handles both
atom anchors and absolute coordinates in a live session. Broken anchors explain
why focus is unavailable. Interaction sets use **Visible**, **Hidden** and
**Hidden by layer** independently of whether the structure has observations.
