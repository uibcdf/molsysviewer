(User_Viewer_Collections)=
# Working with several views

Keep two systems in the same notebook output when you want to switch between
them without losing your place. Each {class}`molsysviewer.View` owns its
system, camera and scene. A {class}`molsysviewer.Viewer` holds the views in
order and selects the active tab.

These examples use the coordinated development versions of MolSysViewer
and MolSysMT. If your notebook uses `MolSysView`, update the constructor
to `msv.View()` and the MolSysMT form string to `"molsysviewer.View"`.
The class also imports from `molsysviewer.viewer`. The factory
`msv.new_view(molsys)` still creates a single view.

## Opening two tabs

Run this cell in JupyterLab. Keep `viewer.show()` on the last line so Jupyter
displays the returned widget. The first tab shows dialanine.

```python
import molsysviewer as msv

view_A = msv.demo["dialanine"]
view_B = msv.demo["pentalanine"]
view_A.title = "Dialanine"
view_B.title = "Pentalanine"
viewer = msv.Viewer(view_A, view_B, title="Peptides")
viewer.show()
```

Click **Pentalanine** or use the arrow keys to focus the tab and press
**Enter**. **Home** and **End** focus the first and last tabs.
In a later cell, wait for the first draw before using the active view.

```python
await viewer.activate_view_async(view_B)
assert viewer.active_view is view_B
assert viewer.views == (view_A, view_B)
```

Use `viewer.activate_view(view_B)` for an immediate choice in a script
without a display. In a live notebook the same call requests a switch
and returns while the canvas draws. If the draw fails, the previous tab
stays active.

## Managing tabs in JupyterLab

Choose **New view** above the canvas to open an empty scene. The button
is also available when only one view is open. After the first draw,
retrieve the new object in Python with `viewer.active_view`.

Use **View actions** (⋯) for the active view. **Duplicate view** uses
`view.extract()` to copy the molecular system, frame and compatible scene
settings. Edits to the copy leave the original coordinates unchanged.
Movie recipes and add-on drafts stay with the original.

| Task | Mouse | Keyboard with a tab focused |
| --- | --- | --- |
| Rename | Double-click the title or choose **Rename view** | **F2**, then **Enter** |
| Reorder | Choose **Move left** or **Move right** | **Shift** with the left or right arrow |
| Remove | Choose **Close tab** (×) for the active view | **Delete**, then confirm |

An amber line marks a tab with unsaved changes. Hover over the line for
the change categories. The dot beside **New view** also covers changes to
the collection, such as a new tab order. Open **Close tab** to review
changes by tab number and title, including edits in hidden tabs.

- **Save and close** saves the entire project as it stands, including the
  tab you are closing. Removing that tab then changes the open collection.
- **Discard and close** removes the tab without saving. The other tabs keep
  their changes.
- **Cancel** or **Escape** leaves the tab and its companion windows open.

Closing a tab removes it from every output following this collection.
Windows pinned to that tab close with it. A separate output created with
`view.show()` and any Python references to the view remain usable.
Call `view.close()` when you want to retire the view itself.

## Keeping a scene visible

Use `view_A.show()` in another cell to keep dialanine visible while the
collection changes tabs. For another output that follows the collection,
use `viewer.show(force=True)`. Clearing the last output releases its
display. Call `viewer.show()` again to return to the same collection.

If you start with an unowned `view`, its first `view.show()` creates a
collection. Retrieve it through `view.viewer` and append another detached
view with `viewer.add_view(view_B)`.

## Choosing what each window follows

Open the canvas popup from the controls. To detach Studio, open the panel
and use **Popout panel to external window**. Each window starts with
**Pin to view**. Select **Follow active view** to follow the collection's
active tab. You can keep the canvas on dialanine while Studio follows
pentalanine, or reverse the two policies.

The header identifies the collection and the target view. Choose
**Show this view** to bring a pinned view back into the notebook canvas.
If a tool is unavailable on the new tab, enable its add-on on that view
and choose **Try again**. A detached panel needs its associated canvas
for picking and image capture.

## Moving a view and returning it

Use a second collection for a separate study. A displayed destination
must draw the view before it can take ownership. Close a pinned companion
first if the host cannot move it.

```python
view_C = msv.View()
other = msv.Viewer(view_C, title="Second study")
await viewer.move_view_async(view_B, other)
assert other.active_view is view_B
await other.rejoin_view(view_B)
assert viewer.views == (view_A, view_B)
other.close()
view_C.close()
```

If the original collection has closed, choose another destination with
`move_view_async`. To detach a view without moving it, use
`viewer.remove_view(view_B)`. Canvas and Studio windows pinned to that
view in this collection close. The object `view_B` keeps its data and
can join a collection again.

Closing the last view in an open collection creates a fresh empty view.
To finish with the entire collection, choose **View actions** → **Close
project**. It closes the collection displays and their companion windows
and detaches all members. In Python, `viewer.close()` detaches them
immediately. Close each view you are done using.

The standalone Qt host gives each independent result its own single-view
window. Use {ref}`User_Export_Project` to carry a collection between kernels.
