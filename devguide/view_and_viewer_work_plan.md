# MolSysViewer work plan for `View` and `Viewer` (approved direction)

**Design checkpoint · 2026-12-23.** The maintainer supports tabbed views
and both **Pin to view** and **Follow active view**. This plan specifies
their behaviour for the canvas and for Studio/Add-ons. The defaults,
API sketches and file format are design choices to test. The application
still uses `MolSysView`. The [current candidate scope](pre_1_0_expansion_work_plan.md#public-contract-before-documentation)
governs release claims until the coordinated migration passes review.

**First engineering step.** Turn the [reproduced Jupyter failure](#two-outputs-in-one-kernel)
into a failing browser regression and fix routing on the current API before
introducing tabs. Then follow the [delivery sequence](#delivery-sequence).
The [human review](pre_1_0_human_review.md) can continue on current sources.

## Why change the model

During the 181L review in JupyterLab, the maintainer opened a copy of the
1,441-atom system and an independent translation by (1, 0, 0) Å. Each
appeared below the original with its own controls. The original retained
its coordinates. Repeating that workflow makes the scientist scroll
between closely related results and remember which output holds each one.

Keep the original, extracted benzene and translated structure in the same
area. Let the scientist name them, switch between them, take one into a
separate window and return it. A Python variable must still refer to the
same scientific object after every one of those actions.

## Design decisions

| Question | Working decision | What must be demonstrated |
| --- | --- | --- |
| What owns the science? | A headless `View` has at most one `Viewer`. Keep the [add-on manager and state](#add-ons-and-studio) on that view. | A calculation and its result survive loss of a renderer without borrowing another view's widget. |
| What owns a display? | A `Viewer` owns order and activation. Give every notebook output, window and panel mount its own [route](#identity-and-routing). | A request from the first output still reaches it after the second opens, changes or disappears. |
| What happens on a switch? | Suspend each affected panel. Retain drafts and pending results with their source. Revalidate before editing. | A hidden view can finish work once. A stale confirmation cannot edit any view. |
| What does a popup control? | Start a [canvas or Studio/Add-ons popup](#popup-targets) pinned. Allow each window to follow a named collection independently. | The visible target, input recipient and action acknowledgement always agree, including after a failed switch. |
| What creates another view? | An explicit presentation normally adds a tab. A new result window owns its own collection. Detaching transfers an existing object. | A blocked window, failed transfer or retry never duplicates the calculation or loses the original. |
| What survives a restart? | Keep single-view MSV. Target a versioned [project](#sessions-and-projects) for collections and opt-in provider data. | Offline recovery reports unsupported content and starts without live actions or windows. |

Target these workflows before freezing the 1.0 examples. Keep independent
molecular storage for the first implementation. Renderer selection needs
[measurements](#rendering-and-molecular-storage). The [client migration](#coordinated-rename)
needs owner agreement on the class path, form key and compatible revisions.
Verify each host separately in the [integration matrix](#integration-matrix).

## Starting point

The source inspection used MolSysViewer `c36a6642` and MolSysMT `eb3afa878`.

| Current behaviour | Where to start |
| --- | --- |
| `MolSysView` allocates a widget or accepts a transport at construction. Notebook display uses a presentation surface. `show()` returns the widget on its first call or when forced. | [Core](../molsysviewer/viewer/core.py), [visibility](../molsysviewer/viewer/visibility.py) |
| `new_view` can populate an existing view. `view.extract` returns a new view with remapped scene objects. Loading several sources into one scene already has distinct semantics. | [Factory](../molsysviewer/new_view.py), [extraction](../molsysviewer/tools/basic/extract.py), [loading](architecture.md#independent-source-loading) |
| An add-on can prepare an independent result, recover it by handle and choose a destination. Presented results can outlive the source. A failed presentation can retry the same result. | [Presentation service](../molsysviewer/presentations.py), [add-on contract](../docs/content/developer/addons.md#presenting-an-independent-result-view), [ownership tests](../tests/test_view_presentations.py) |
| Jupyter mounts results below the source or opens a browser window. Qt creates a separate native window and channel in the same application. | [Notebook surface](../molsysviewer/js/src/ui/presentation-surface.ts), [Qt application](../molsysviewer/standalone_qt/application.py) |

These paths are the migration baseline. In particular, a tab bar alone
would still leave every hidden widget, controller and molecular payload
with its existing lifetime.

### Runnable baseline

This control ran on the development sources in `MolI_dev@3.14` with
Python 3.14.10. It checks the existing form name and the local 181L input.
Keep the scientific assertions through the rename. Update the form
expectation when MolSysMT settles its public key.

```python
import molsysmt as msm
import molsysviewer as msv

source = msm.systems["T4 lysozyme L99A"]["181l.bcif.gz"]
with msv.new_view(source) as original:
    assert msm.get_form(original) == "molsysviewer.MolSysView"
    ligand_indices = msm.select(original.molsys, selection="group_name == 'BNZ'")
    assert list(ligand_indices) == [1299, 1300, 1301, 1302, 1303, 1304]
    with original.extract(selection=ligand_indices) as ligand:
        assert ligand.molsys.get_n_atoms() == 6
        assert original.molsys.get_n_atoms() == 1441
```

### Two outputs in one kernel

**Reproduced on 2026-12-23, fix pending.** A focused variant of the
[result plot notebook](../tests/_jupyter_result_plots.py) and
[browser driver](../tests/_jupyter_result_plots.mjs) ran on MolSysViewer
`07993cb2` in `MolI_dev@3.14`, Python 3.14.10, JupyterLab 4.6.6 and
headless Chrome 159.0.8154.58 with SwiftShader. The kernel checked paths
and file digests for six imports against the launcher. This was a source
diagnostic with a real kernel and two outputs, outside installed-pair and
visible GPU qualification.

1. Run only the first cell from the fixture in a fresh notebook. In
   **Saved result scores**, click **Saved pose A**. Wait for its result
   canvas in cell 1.
2. Run `display(view)` in cell 2. Wait for both cards. Click **Saved pose B**
   in **cell 1**. The new canvas appeared in cell 2. The counts for B in
   cells 1 and 2 were `[0, 1]`. Expect `[1, 0]`.
3. Replace cell 2 with `print("cleared")` and run it. Wait for the card to
   disappear. Click **Saved pose A** in cell 1 again. The UI reported
   “The notebook output is unavailable.” The kernel received A, B, A and
   `presentations.records()` reported `shown`, `shown`, `prepared`.
   Expect a second A canvas in cell 1 and a successful acknowledgement.

The [surface registry](../molsysviewer/js/src/ui/presentation-surface.ts)
stores one opener per model ID. The second mount replaces the first
and its cleanup removes the entry. The [caller](../molsysviewer/js/src/index.ts)
looks up the shared host before the per-client acknowledgement can help.
Bind the opener to the initiating output at mount. Route its popup actions
through that same output. Extend the [live guard](../tests/test_result_plots.py)
with both display orders, both removal orders and a delayed reply after
remount. Inspect the actual cell, result key, canvas and kernel state.
The [earlier independent result work](https://git.uibcdf.org/MolI/molsysviewer/issues/259)
covered the choice of destination.

## Object model

| Object | Proposed responsibility |
| --- | --- |
| `MolSys` | Molecular data and scientific analyses under MolSysMT ownership. |
| `msv.View` | One independently addressable scene, possibly empty. It owns its molecular binding, source mappings, representations, regions, selection, measurements, annotations, camera, frame, Movie, visual history and per-view add-on state. |
| `msv.Viewer` | An ordered collection of views, its title, active view, tab actions, display dimensions, layout and allocation of rendering resources. |
| Presentation | A notebook output, native window or synchronized popup. A canvas is the drawing surface within a presentation. |
| Project | A portable record of a visualizer and the views selected for recovery. |

A visualizer retains its members. `view.viewer` exposes the owner or
`None`. Keep an implicit collection reachable while its display or a
member is retained in Python so clearing a cell cannot lose sibling tabs.
Break the membership link on removal. With no external owners the whole
group must be collectible. Additional presentations gain no membership
rights. Keep the existing Studio meaning of *workspace* for core and
add-on tools.

Give each view a stable identity and an editable title. Renaming and
reordering change only presentation. Use the object or its ID for commands
and recorded relationships. Expose `viewer.views` as a read-only ordered
snapshot. Allow duplicate titles, disambiguate them visibly and omit
title-based addressing. A derived view keeps
its source identity, revision, operation, parameters, units and available
atom and structure mappings even after the source closes.

Keep scientific methods on the view. An explicit read of
`viewer.active_view` returns the object selected at that instant.
Avoid implicit forwarding such as `viewer.molsys`. An analysis in a
re-executed cell must target the object named by the code.

## Proposed Python experience

These examples describe the intended API. Each workflow starts with the
imports and `source` from the [baseline](#runnable-baseline), plus
`from IPython.display import display`.

### One view in a notebook

```python
view = msv.new_view(source)
assert view.viewer is None
display(view)
viewer = view.viewer
assert viewer.active_view is view
```

Creating, loading, querying, styling, extracting and saving a scene should
work without opening a window or allocating a widget or WebGL context.
First display of an unowned view creates its visualizer. A final cell
expression works like explicit display. A script can keep the view detached.
Operations needing a live draw must identify or explicitly obtain a
renderer. Report unavailable capabilities before starting dependent work.

### Interactive first

```python
viewer = msv.Viewer(title="181L study")
original = viewer.active_view
display(viewer)
```

An empty visualizer starts with one empty view and the welcome card.
Loading 181L there populates that same object. After creating an independent
result in Studio, the scientist can bind it in Python with
`translated = viewer.active_view` or retrieve it from `viewer.views`.
Studio creates no names in the kernel's user namespace.

### Explicit composition

```python
original = msv.new_view(source)
ligand_indices = msm.select(original.molsys, selection="group_name == 'BNZ'")
ligand = original.extract(selection=ligand_indices)
original.title = "181L"
ligand.title = "Benzene"

viewer = msv.Viewer(original, ligand, title="181L study")
viewer.activate_view(ligand)
assert viewer.views[0] is original
assert viewer.active_view is ligand
display(viewer)
```

Use `msv.View()` for an empty scene and `msv.new_view(source)` for
molecular input. Reserve positional arguments to `msv.Viewer(*views)`
for individual views. This leaves lists of complementary forms and
multiple molecular sources with the existing loaders. Keep
`msv.new_view(..., view=...)`, `msm.view(...)`, extraction and session
loading bound to individual views. Python calculations open no tabs.

Supplying views starts the collection with exactly those objects and
activates the first. Validate all arguments before changing membership.
Reject closed, duplicate and already owned views. `viewer.add_view(view)`
appends without changing focus. `viewer.activate_view(view)` selects
explicitly. `viewer.remove_view(view)` returns the detached object.
Use `viewer.move_view(view, destination)` for an atomic transfer between
owners. A headless activation changes the logical choice immediately.
A visible activation commits after the first correct draw.

## Tabs and windows

With one view, keep the canvas unobstructed and make **New view** reachable.
When a second view joins, show a single row of tabs with the active title,
close controls and a new-view action. Results derived from another result
join that same row. Preserve the scientific lineage separately.

| User action | Proposed effect |
| --- | --- |
| New view | Add an empty scene. Opening a file into an empty scene uses it. Keep explicit add, append and replace operations within a scene. |
| Show independent result | Prefer a new tab after the user requests presentation. Keep the notebook output and separate window choices where supported. Activate only after a successful first draw and while the request still has focus. |
| Duplicate view | Copy the compatible visual state into a new view with independent edits. Start with independent molecular storage. |
| Copy system or extract subset | Preserve the provider's data semantics. Showing the result creates a view. Core `view.extract` retains its own scene transfer rules. |
| Rename or reorder | Offer double-click and keyboard-accessible actions. Keep focus visible and the original Python reference valid. |
| Detach tab or move to another visualizer | Transfer the same view to a new or existing collection. Rejoin uses the same operation in reverse. |
| Open synchronized window | Add a presentation with a [target policy](#popup-targets). Closing the mirror retires only that presentation. |

Studio actions, picking, plots and shortcuts target the view identified
in their own window. Test tab overflow, keyboard navigation, fullscreen,
docked and detached Studio, focus return and both
light and dark backgrounds. Keep tab navigation distinct from Movie's
internal tabs. Reserve simultaneous comparison and camera linking for the
[comparison work](pending_proposals/post_1.0/multiview_split_screen.md).

### Popup targets

Offer a keyboard-accessible, mutually exclusive choice in each canvas
and detached Studio/Add-ons header. Show the current **view title**,
collection and **mode** in the window and its accessible name. Update on
rename and disambiguate duplicate titles. When a pinned panel controls
a background view, show both names, for example **Editing 181L · Active
tab Benzene**. Announce a target change, keep the target visible in
fullscreen and name it again in edit confirmations.
Make **Show this view** an explicit way back to the target tab. Focusing
or typing in a pinned window never changes the selected tab.

| Window opened on 181L | After the main tab changes to Benzene |
| --- | --- |
| Canvas · **Pin to view** (default) | Keep 181L visible and interactive. Its camera, selections, frame and playback stay synchronized with other displays of 181L. |
| Canvas · **Follow active view** | Draw Benzene and bind its controls. The next tab change in this same `Viewer` updates the same window. |
| Studio/Add-ons · **Pin to view** (default) | Keep the 181L tools, draft and results. Actions still affect 181L. Benzene can open its own local Studio. |
| Studio/Add-ons · **Follow active view** | Suspend the 181L panel and show the corresponding tool on Benzene with Benzene's own state. Show a reason and disable unavailable actions if the add-on, data or capability is missing. Never enable a provider implicitly. |
| [DataCard](../molsysviewer/js/src/ui/floating-data-card.ts), result plot or Cycles preview | Stay bound to the originating result, view and applicable revision or render job. Omit the mode selector. Mark stale input or retire a removed result. |
| Independent result window or detached tab | A separate `Viewer` selects its own tabs. It has no link to the active tab in the source collection. |

Open a Studio popup on the exact view shown by the initiating canvas,
including a mirrored canvas. Start pinned even if that canvas follows
tabs. The two selectors are independent. **Pin to view** captures the
current committed target. **Follow active view** identifies the target's
owning `Viewer` and immediately requests its active view. Thereafter only
that collection's committed activations count, including Python and other
outputs of the same collection. Disable follow without a live owner.

A pinned Studio can inspect or edit A while B occupies the main canvas.
For picking, placement or capture, use the initiating canvas only if it
still shows A. Otherwise require an explicit choice of another live A
canvas or offer **Show this view**. Keep the action disabled until that
canvas is ready. A click in B can never finish a gesture started on A.

Retain the [popup contract](canvas_popup_contract.md) for user gestures,
authenticated adoption, local layout and blocked windows. Hide the
initiating Studio shell only after the panel is ready and only while it
represents the same target. If the two windows diverge, restore the
source's own controls. When the popup closes, restore Dock/Float, the
local panel and focus in the initiating output if it still shows that
view. Otherwise remember its layout for the next visit. Never activate
another tab or overwrite its local draft to return a panel. If the
initiating canvas popup closes first, the adopted Studio can remain
connected through its host output. Retire its return observer. Loss of
that host closes its dependent windows and revokes their channels.

### Switching a target safely

1. **Freeze the input of the changing endpoint.** Remember its old
   binding. End hover, drag, picking, point placement and keyboard
   gestures. Suspend the panel and invalidate previews and uncommitted
   confirmations. A pinned window still on A keeps operating on A.
2. **Prepare the new binding.** Resolve the new view and revision in
   Python. Obtain a fresh authenticated route and panel mount. Bootstrap
   current state, including selection and available actions. A panel-only
   window needs a context acknowledgement without a local WebGL canvas.
3. **Commit once.** Check the latest requested target, generation and
   readiness together. Publish the title, controls, data and destination
   together before accepting input. Late A → B → A completions cannot
   reactivate B or reuse an earlier mount of A.
4. **Recover on failure.** A failed main draw leaves the old tab usable.
   If a follower fails after the main tab commits, keep that window
   inactive with the requested target and a retry action. Clear stale
   content. A late acknowledgement cannot change the committed tab.

### Transfer and return

Prepare the destination and its first draw while the source retains
membership. Validate the destination host, expected owners and revisions
again at commit. Move membership, select the moved tab in the destination
and choose the source's next tab atomically. Transfer pinned companions
with the same view through fresh bindings. Followers stay with their
original collection. If the host cannot reattach a pinned window, explain
which one must be closed first and leave the move unapplied. On failure
release temporary windows, channels and graphics. Rejoin at the former
position when available. If the old owner is gone, offer another live
destination and keep the detached window intact.

### Jupyter and desktop

In Jupyter, the first display of an unowned view provides the area where
Studio can add tabs. Displaying an already owned `view` in another cell
pins that output to the named view. Displaying `viewer` follows the
collection's active tab. Two displays of the same visualizer share its active choice.
An independent visualizer in another cell has its own choice. Route actions
and acknowledgements through the output that initiated them. A browser
window remains connected to its kernel. Preserve `show()` suppression of
repeat displays and give `show(force=True)` the same safe route as a fresh
display. Keep explicit widths on height changes. A view can supply initial
dimensions to its implicit collection. Subsequent tab changes must leave
the host's size alone.

In standalone Qt, one window presents a visualizer. Reuse the application
and GUI thread for another window. Maintain the same Python operations
and tab semantics across hosts. Verify native page, profile and bridge
retirement when moving or closing a tab. Restrict moves to compatible live
hosts. Use saved files for transfer across processes or kernels. Keep the
[standalone support level](standalone_direction.md) and embedded clients'
existing transport and security policies. Native independent Qt result
windows exist today. [Qt popup parity](pending_proposals/post_1.0/qt_popout_parity.md)
remains a separate target under `uibcdf/molsysviewer#51`. Qualify native
window creation, authenticated handoff, focus, teardown and both modes
on a visible GPU host before offering them there. Keep unsupported actions
unavailable in the meantime. Single-view HTML exports retain their
existing frontend capabilities. They cannot offer a live collection or
Python-backed tools.

## Add-ons and Studio

Extend the [panel contract](addon_panel_widget_contract.md#independent-window-ownership)
and respect [scientific ownership](core_and_addon_boundary.md#python-studio-and-add-on-integration).
Providers keep receiving an explicit `View`. They must never look up
`viewer.active_view` to finish work, dispatch a callback or select a result.

| Owner | State and lifetime |
| --- | --- |
| Package registry | Discovered specifications and factories. Registration makes a provider available for independent activation. |
| `View` | Enabled set, `state_factory` instances, shared add-on state, scientific results, jobs and prepared presentation handles. Move the authoritative values behind `AddonPanelWidget.state` and `set_state` out of [`view.widget.addon_states`](../molsysviewer/addons.py). Widgets project them. |
| `Viewer` | Tab membership and requests to present an existing result. Never share provider instances across members. A duplicate starts with fresh instances and only explicitly copyable data. |
| Window and view | Local Studio position, navigation and bounded input drafts keyed by logical window, view, add-on and panel. Two windows editing A may hold different drafts. |
| Current mount | Live Python panel instance, DOM, listeners, frame subscriptions, transient previews and review authority. No instance is rebound from A to B. |

### Panel lifecycle

Today [mounting another panel](../molsysviewer/viewer/panel_mode.py)
calls `on_unmount`. The [MolSysMT task panel](https://git.uibcdf.org/MolI/molsysmt/src/commit/eb3afa878471cc301a7fd75f856b8b6f81f68331/molsysviewer_molsysmt/_task_panel.py)
can close an unpresented result there. Preserve deliberate abandonment while
giving a temporary switch a separate path.

| Transition | Required effect |
| --- | --- |
| Mount | Create the panel for this window and view. Deliver fresh provider context after its listeners are ready. |
| Suspend on switch, rebind or eviction | Save bounded inputs and units. Transfer pending handles to the source view. Stop panel subscriptions, timers and input, revoke the mount and invalidate review tokens. Keep accepted work running. |
| Resume | Restore only the matching draft. Recheck system revision, units, frame, selection and edit status. Refresh data, subscribe once, recover the original result handle and require a fresh review before applying. |
| Close, discard or disable | Invoke terminal cleanup once per instance. Discard only work explicitly abandoned by its owner. Already presented results survive panel closure. Disabling an add-on affects all its mounts on this view only. |

Add optional suspend/resume hooks with a reason and a path to rebuild
from saved inputs after eviction. For a legacy panel that cannot suspend
safely, keep its live instance isolated on its original view while needed.
Block event delivery to inactive mounts. If this cannot protect drafts,
pending results or review authority, disable follow for that panel with
an explanation. Before leaving a local editor offer to pin it, discard
explicitly or cancel. Never silently call terminal cleanup on a switch.
Test the old navigation and discard paths alongside the new transitions.

### Presenting a result

Extend [`ViewPresentations`](../molsysviewer/presentations.py) with a common
destination chooser and default for the requesting output. Use it for
panel controls and [plot actions](../molsysviewer/js/src/managers/viewer-controller.ts).
Replace provider-specific two-button assumptions such as the
[MolSysMT result card](https://git.uibcdf.org/MolI/molsysmt/src/commit/eb3afa878471cc301a7fd75f856b8b6f81f68331/molsysviewer_molsysmt/_panel_widgets.py).

| Host capability | Result placement |
| --- | --- |
| `tab` (preferred when available) | Add the prepared view once to the source's collection. Reveal it only if the initiating action still owns focus. Otherwise mark the new tab ready. |
| `notebook` | Show the independent result under the initiating notebook output, including requests from its popup. |
| `window` | Open an independent collection with that result. Require a fresh gesture where the browser requires it. |

Offer only supported destinations and make the default visible. With no
display, keep the result accessible in Python. Preparation is separate
from showing. Recheck the destination before committing. A stale owner,
blocked window or failed draw leaves the same handle available for retry.
Showing an already adopted result reveals its existing home or requests
an explicit move. Use a separate action to duplicate it.

## Lifetime and work in progress

| Event | Proposed outcome |
| --- | --- |
| Switch tabs | Retain the scene, camera, frame, selections, history and drafts. Pause interactive playback only when the last visible canvas of that view disappears. |
| Close a popup | Retire only that endpoint and its dependent channels. Return Studio locally. A mirrored canvas cannot close the underlying view. |
| Clear a cell output | Retire that output and its dependent endpoints. Other displays and reachable Python objects survive. Never redirect pending UI requests to another cell. |
| Close a tab | Remove membership and close that collection's pinned companions for this view after warning about unsaved local work. Separate pinned notebook outputs and Python references survive. For an active tab choose its right neighbour, falling back to its left neighbour and finally a fresh welcome view. |
| Close the visualizer | Retire its presentations, detach its members and avoid creating another welcome view. Offer save, discard or cancel for unsaved desktop work. A detached window can also rejoin before closing. |
| Call `view.close()` | Retire that view explicitly, cancel its pending visual requests, detach it everywhere and release resources. Repeated close is safe. Other presented results survive. |
| Restart the kernel | Revoke old endpoints. Recover from saved state with fresh runtime identities. |

The current result **Close view** action closes the underlying object.
Changing the tab close action to removal needs explicit UI wording and
lifecycle tests. Audit the strong result registry, panel callbacks, widget
registry and native owners. When only internal bookkeeping references
remain, unowned results must be collectible. Track weak references and
actual disposal independently. Avoid inferring user intent from Python
reference counts.

### Identity and routing

Extend [transport ownership](transport_state_ownership.md) and
[message routing](runtime_message_router.md). Resolve each binding on the
trusted host. These are logical identities, independent of wire spelling.

| Identity | What it distinguishes |
| --- | --- |
| Live view and collection | The existing wire `viewer_id` still identifies one view. Use a distinct collection ID for activation, order and moves. Neither titles nor tab positions can route work. |
| Session, output and endpoint | Each attachment has a session. Every render of one widget model has a separate output identity. Authenticate its canvas, popup and panel endpoints and retire them independently. |
| Mount generation | Issue a fresh generation on every bind, including a return to the same view, endpoint, add-on and panel. Reject retired sends, acknowledgements, delayed modules and callbacks. |
| Operation and result | Correlate each request with the original binding and applicable molecular, scene and frame revisions. The current `presentation_id` identifies a prepared result. Keep it separate from a window or mount identifier. |

Check endpoint, generation and provider membership at the panel bridge
before invoking the public Python action. Preserve the existing small
panel protocol. A client-supplied ID cannot confer authority. Test a stale
submit after remount, a delayed close after reordering and a duplicated
acknowledgement. Each accepted edit creates at most one history entry.

### Work completing in the background

Separate acceptance of a scientific result from delivery to a live UI.
An accepted job belongs to its source view and frozen inputs. Preserve
[`post_to_owner`](../molsysviewer/addons.py) dispatch independently of
renderer residency. A caller requiring a host loop must see it as
unavailable before submission when no dispatch is possible.

* **A valid result for hidden A** updates A once and signals readiness
  without stealing focus from B. Deliver local feedback only to a still
  matching mount. A resumed panel reads the current result from A.
* **A changed or closed source** cannot receive a stale edit. Report
  a changed input, keep a valid independent result with its provenance
  where possible, and retire callbacks on terminal close. A pending
  managed edit still blocks conflicting actions on that view.
* **An endpoint-dependent operation** such as PNG capture finishes
  against its original surface and frame or returns an explicit
  cancellation. A frozen Movie, work-file snapshot or Cycles job keeps
  its approved inputs. Never substitute the newly active canvas.

## Rendering and molecular storage

Target one active interactive renderer per visible area. A second visible
output or a synchronized window has its own cost. Measure idle contexts,
background rendering and retained buffers as well as the visible draw.
Maintain one playback and Spin/Swing clock per view. Today the original
canvas drives its mirror. Before reusing that canvas for B, hand off A's
clock and last applied frame to a surviving renderer or retain the
authority and count its cost. Check that pinned A continues at the
requested rate without double steps. A panel-only window needs no extra
renderer.
Keep the [Mol* integration](molstar_compatibility.md) and
[optional Blender workflow](pre_1_0_rendering_work_plan.md#what-the-scientist-sees)
independent of the tab layout. A prepared Cycles job must follow its
approved scene even while the scientist explores another structure.

| Strategy to measure | Main trade-off |
| --- | --- |
| Keep every view mounted | Reference for switching speed. Count the WebGL contexts and memory retained by hidden tabs. |
| Reuse a renderer and restore the selected scene | Bound graphics residency. Measure reconstruction time and check every restored scientific and visual property. |
| Reuse a renderer with a bounded cache | Preferred experiment. Record what is retained, eviction cost and invalidation after edits, resize or context loss. |

Before eviction, capture the applied frame and camera from the correct
surface. Keep canonical state outside the cache. Never evict the only copy
of an unsaved draft. Restore from the current revision after a hidden
Python edit. On failed restoration, keep the previous tab usable and make
the failed activation retryable.

Start with independent molecular copies. Loading the same trajectory twice
can dominate host memory even with a single WebGL context. Compare that
cost with immutable sharing or copy-on-write in a separate MolSysMT review.
Require evidence for coordinate edits, topology changes, direct array
aliases, analysis invalidation and failure during mutation before sharing
storage. The [linked edit design](linked_molecular_edits_design.md) describes
the limits of observing native changes. A shared mutable system with
unobserved writes would let one tab silently invalidate another.

## Sessions and projects

Keep [single-view MSV recovery](session_reproducibility.md#the-session-file)
and `msv.load_session(path)` returning one view. Include a round trip for
older files. Store the new title and provenance in versioned metadata
separate from the scientific source label. Accept missing metadata on
older sessions.

Propose a distinct, versioned project format. The names and extension are
provisional.

```python
viewer.save_project("181L_study.msvp")
reopened = msv.load_project("181L_study.msvp")
```

| Proposed member | Content |
| --- | --- |
| `manifest.json` | Format version, member IDs, kinds, relative archive paths and digests. |
| `viewer.json` | Project title, ordered view IDs, titles, active ID, portable layout and provenance links. |
| `views/<id>.msv` | A self-contained session per molecular view using the existing reader and writer. |
| `views/<id>.json` | A versioned empty or shape-only scene with its kind, visual state and camera. |
| `addons/<id>/<provider>.json` | Optional portable data for a view, declared by the provider and versioned separately. |

Reject any unrepresentable view with its title and reason.
Freeze the membership and participating revisions for the save. Refuse
incoherent snapshots, write atomically and preserve the previous file on
failure. Check relative paths, duplicate members, versions, integrity and
references before publishing the recovered collection. Opening a project
twice creates independent live identities. Exclude live handles, processes,
credentials and executable actions. Recovery must work offline without
the original input paths or Blender installed. Evaluate archive
deduplication separately from sharing mutable data in memory.

### Provider recovery

Keep `state_factory` objects ephemeral. A provider may opt in with
validated data, schema version, compatible input fingerprint and explicit
restore/migration rules. Preserve portable core visuals independently.
Never serialize a Python instance, ESM, callbacks, review tokens, local
drafts, pending jobs or endpoints. Show the user which transient work
will be omitted before saving. No save or reopen may trigger calculation,
launch a popup or grant edit authority.

If a provider is absent, disabled or newer than supported, open the
reproducible core scene and report the unavailable tools per view.
Preserve validated opaque optional data on resave or stop with an
explicit choice to omit it. Reject missing required content and corrupt
members before replacing the current project. Test both paths offline
with the provider absent and with an incompatible schema.

## Coordinated rename

Make `View` the actual class name in a declared breaking change under the
[engineering rules](engineering_rules.md#2-contracts-are-normative). Plan a
coordinated switch without a compatibility alias. A Python import alias
alone cannot repair class-name detection.

1. **Inventory the boundary.** Check top-level and nested imports, lazy
   exports, type annotations, diagnostics, ArgDigest, templates, examples,
   generated inventories and the declared package compatibility range.
   Distinguish the Python class path from the MolSysMT form key and the
   transport identifiers. Agree the final spellings with MolSysMT.
2. **Prepare the paired changes.** The MolSysMT
   [detector](https://git.uibcdf.org/MolI/molsysmt/src/commit/eb3afa878471cc301a7fd75f856b8b6f81f68331/molsysmt/form/molsysviewer_MolSysView/is_form.py)
   compares the exact module and class name. Its
   [form registration](https://git.uibcdf.org/MolI/molsysmt/src/commit/eb3afa878471cc301a7fd75f856b8b6f81f68331/molsysmt/form/molsysviewer_MolSysView/__init__.py),
   converters, `msm.view`, validators and
   [tools add-on](https://git.uibcdf.org/MolI/molsysmt/src/commit/eb3afa878471cc301a7fd75f856b8b6f81f68331/molsysviewer_molsysmt/tools.py)
   need review alongside the [local view validator](../molsysviewer/_private/argdigest/argument/view.py).
   MolSysMT owns review and integration through its PR process.
3. **Check clients.** Known direct imports include
   [OpenCASTp](https://git.uibcdf.org/MolI/opencastp/src/commit/848f37c141e01b41550063fe541a057923e21da2/src/molsysviewer_opencastp/__init__.py),
   [PharmacophoreMT](https://git.uibcdf.org/MolI/pharmacophoremt/src/commit/1afc18c5a08e0e78744c8a91280f2a1b1d623531/pharmacophoremt/_private/viewer.py)
   and [Sabueso](https://git.uibcdf.org/MolI/sabueso/src/commit/e6487b9158f082e4cb27f4c952acd7b0e721f072/sabueso/explorer/_molecular.py).
   Refresh the [consumer inventory](#integration-matrix), including
   BindingMT and ElastNetMT, before the change.
   Arrange owner checks for discovery, dimensions, result presentation and
   embedded transport. Preserve the ability to supply an existing view.
4. **Switch on verified revisions.** Exercise imports in both orders,
   `msm.get_form`, selection, extraction, conversion, `msm.view`, session
   recovery and add-on startup. Verify that a visualizer cannot be
   mistaken for a molecular form. Record compatible revisions, dependency
   floors and the previous working pair. Keep the working pair available
   if any receiving check fails. Review [API classifications](../devtools/public_api_stability.json)
   and regenerate inventories only after reviewing the changes.

## Delivery sequence

| Phase | Work and evidence needed to exit |
| --- | --- |
| 0 · Current regression and baseline | Repair [two-output routing](#two-outputs-in-one-kernel) before the rename. Record the failing and passing notebook case, 181L performance, client revisions and work owners. |
| 1 · Separate scene and display | Move add-on state and result ownership off the widget. Demonstrate headless use, suspend/resume, explicit rendering and cleanup. Audit `view.widget`, `show()`, `post_to_owner` and `set_dimensions()`. |
| 2 · Public objects and migration | Implement membership, naming, activation, removal and transfer through Python. Exercise the [coordinated rename](#coordinated-rename) with clients before integration. |
| 3 · Renderer experiment | Compare the three strategies on real Mol*. Select a resource budget and demonstrate correct recovery after eviction, context loss and hidden edits. |
| 4 · Jupyter and Studio | Implement the destination chooser, tabs and both popup modes. Pass the [mixed-window exercise](#mixed-window-exercise) in a real kernel, including late replies, keyboard use and fallback. |
| 5 · Standalone and embedding | Repeat supported actions in visible Qt. Confirm native disposal, transport isolation, capability gating and a client embedding. Record unsupported popup cases separately. |
| 6 · Portable work | Verify old MSV files, view titles and provenance. Recover relocated projects with and without providers. Reject incomplete or corrupt saves without losing existing work. |
| 7 · Review and handoff | Repeat affected human and installed checks. Update the owning contracts, public reference, tutorials, migration notes and [candidate checklist](checkpoints.md#candidate-acceptance-checklist) for the approved scope. |

### Integration matrix

MolSysViewer owns presentation, routing, lifecycle and host tests.
Request provider-side changes and scientific assertions from the
respective owners. Repeat the affected cases with compatible installed
inputs before claiming published compatibility.

| Boundary | Evidence to obtain |
| --- | --- |
| MolSysViewer core | Empty, shape-only and molecular tabs. Two outputs, two collections and both popup kinds. Test stale generations, disabled capabilities, cancellation and cleanup with the [panel](../tests/test_addon_panel_endpoints.py) and [presentation](../tests/test_view_presentations.py) guards. |
| MolSysMT tools | Preserve the System and Geometry prepared results through a switch. Verify translations, units, selection and review invalidation. Deliberate discard and ordinary panel navigation must still release abandoned handles. |
| [OpenCASTp](https://git.uibcdf.org/MolI/opencastp/src/commit/848f37c141e01b41550063fe541a057923e21da2/src/molsysviewer_opencastp/_runtime.py) | Complete a cavity calculation while hidden or pinned. Check source revision, stale input rejection and restored cavity selection. |
| [BindingMT](https://git.uibcdf.org/MolI/bindingmt/src/commit/de20049f73cdd905bb04e244480a4bed2febc125/molsysviewer_bindingmt/panels/_base.py) | Preserve pose identity and filters. Verify exactly one frame subscription per live panel after repeated suspension and none after teardown. |
| [ElastNetMT](https://git.uibcdf.org/MolI/elastnetmt/src/commit/e9be14875650f6c6e58c9957fe442deaccc0db3f/molsysviewer_elastnetmt/panels/sampling.py) | Preserve prepared sampling and mode results across switches. Open once and release abandoned handles on discard. |
| PharmacophoreMT | Recheck construction and existing-view input. A point placement started in A cannot commit on B. |
| Sabueso and Qt | Reopen the embedded 3PTB panel after retiring the old iframe. Verify five poses, `pose_1` at position 4 and frame 0, inspector and filter. Preserve [same-origin module delivery](addon_panel_widget_contract.md#client-rendered-remote-sessions) and the client's security policy. |

## Acceptance exercise

Start with the [181L notebook and Movie inputs](pre_1_0_human_review.md#studio-in-jupyterlab)
in `MolI_dev@3.14`. Run the equivalent visual actions in standalone Qt.
The following are proposed checks for the new design.

1. Open 181L, dock Studio, pick and label a benzene atom. Record its
   identity, the source coordinates, camera and 1,441-atom count.
2. Present the copy, extract benzene and translate the original by +1 Å
   along X as an independent result. Check the resulting displacement,
   unchanged original and mapped ligand identity. Rename and reorder the
   tabs. Verify the same Python references and independent selections.
3. Display the original in another cell while the translation is active.
   Confirm the original stays pinned there and the collection still shows
   the translation. Issue a capture from the original and switch tabs
   before completion. Inspect the saved image and camera. Repeat with an
   interrupted request and a late reply. Check that no other view receives
   the result.
4. Detach, rejoin, close a tab and reattach the retained Python object.
   Reopen a relocated project and verify
   tab order, active identity, individual cameras, titles and provenance.
   Close the original and exercise its surviving results. Clear an output,
   redisplay and retire the whole collection. Repeat with a blocked popup.
5. Use pentalanine structures `[0, 8, 3]` to catch wrong-frame recovery.
   Verify the actual draw, Movie keys, picks and camera after switching,
   editing a hidden view and reopening saved work in a fresh process.
6. Compare one, two and ten tabs, then 30 open/switch/close cycles in
   one kernel against a matched single-view control. Report cold and warm
   time to a correct interactive draw, median and p95 switch time, settled
   and peak RAM and GPU memory, active contexts, widgets, controllers and
   retained views. Repeat on a representative trajectory. Record unknown
   measurements explicitly. Set acceptance budgets from the measured
   baseline before choosing a strategy.

### Mixed-window exercise

Use the same 181L input. Record the view ID, output, mount generation,
revision, request and applied frame beside each observation. Run all
four combinations of canvas and Studio/Add-ons modes, including Studio
opened from the external canvas. The sequence below exercises the two
mixed combinations. Repeat with both windows pinned and both following
using the [target table](#popup-targets). Hold delivery of the real
calculation until step 3 to make the ordering reproducible.

1. Pin a canvas to 181L. Start an OpenCASTp cavity calculation there.
   Prepare an independent MolSysMT translation in the original output.
   Leave it unpresented. Open Studio separately and choose
   **Follow active view**. Use Python to add and activate the extracted
   Benzene view without abandoning the translation panel.
2. Verify the external canvas still shows 181L. Inspect the popup title,
   available tools and draft for Benzene. Return to 181L and check that
   the same translation handle remains available. Open it once. Repeat
   with a pending edit preview and require fresh review on return.
3. Pin Studio to 181L and let the canvas follow the collection. Activate
   the translation, rename it and detach it. Verify the pinned tools
   still address 181L. Complete the cavity job against its original
   revision without changing focus. Repeat with a changed source and
   check that no stale geometry appears. Rejoin the translation.
4. Switch rapidly A → B → A with delayed replies, a disabled provider
   and a failed mount. Try closing each popup first, then the source tab
   and the notebook output in separate runs. Verify the visible target,
   input lock, focus, local layout, playback clock and cleanup at each step.
5. Save, relocate and reopen the project in a clean kernel. Compare the
   original and translated coordinates, six mapped benzene atoms, titles,
   cameras, active tab and recovery report. Confirm no job or popup starts
   on load. Repeat the cycle measurement with weak references, pending
   handles, listeners, subscriptions, popup channels and clocks counted.

### Evidence

Extend the existing [lifetime](../tests/test_view_lifecycle.py),
[Jupyter](../tests/_jupyter_widget_lifecycle.py),
[Qt](../tests/test_qt_presentations.py), [Movie](../tests/test_movie_async_ownership.py),
[capture](../tests/test_studio_live_capture.py) and
[session](../tests/test_session_bundle.py) checks. Reuse the
[physical GPU measurements](performance/181l_interaction_20261215.md)
and [shared data inventory](development_data.md). Record exact source or
installed inputs, runtime, host, GPU and results for each run. Keep human
observations, source tests and installed-pair qualification distinct.
