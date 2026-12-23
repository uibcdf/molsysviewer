# MolSysViewer work plan for `View` and `Viewer` (proposed)

**Design discussion · 2026-12-23.** Review this proposal before settling the
1.0 examples and public API. The maintainer is open to renaming the actual
`MolSysView` class now, while the known clients are libraries. The API
sketches, tab behaviour, project format and delivery sequence below await
review. The [current candidate scope](pre_1_0_expansion_work_plan.md#public-contract-before-documentation)
continues to govern release claims.

**Next discussion.** Walk through the [181L exercise](#acceptance-exercise)
and settle the [open decisions](#decisions-for-review). Start implementation
only after choosing the scope. The existing [human review](pre_1_0_human_review.md)
can continue on the current development sources.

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

## Object model

| Object | Proposed responsibility |
| --- | --- |
| `MolSys` | Molecular data and scientific analyses under MolSysMT ownership. |
| `msv.View` | One independently addressable scene, possibly empty. It owns its molecular binding, source mappings, representations, regions, selection, measurements, annotations, camera, frame, Movie, visual history and per-view add-on state. |
| `msv.Viewer` | An ordered collection of views, its title, active view, tab actions, display dimensions, layout and allocation of rendering resources. |
| Presentation | A notebook output, native window or synchronized popup. A canvas is the drawing surface within a presentation. |
| Project | A portable record of a visualizer and the views selected for recovery. |

A view can exist without a visualizer and belongs to at most one at a
time. A visualizer retains its members. `view.viewer` exposes the owner
or `None`. Additional presentations can show the same view without gaining
membership rights. Keep the existing Studio meaning of *workspace* for
core and add-on tools.

Give each view a stable identity and an editable title. Renaming and
reordering change only presentation. Use the object or its ID for commands
and recorded relationships. Index lookup follows the current order. If
title lookup is offered, reject ambiguous matches. A derived view keeps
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

Use `msv.View()` for an empty individual scene. Supplying existing views
starts the collection with exactly those objects and activates the first.
Support incremental `viewer.add_view(view)` and `viewer.remove_view(view)`.
Validate the entire input before changing membership. Reject duplicates
and require an explicit move from another visualizer. Keep `msv.new_view(..., view=...)`,
`msm.view(...)`, extraction and session loading bound to individual views.
Python calculations return their results without opening tabs.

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
| Detach tab or move to another visualizer | Transfer the same view after the destination confirms readiness. Preserve the old presentation on failure. Allow rejoining. |
| Open synchronized window | Mirror the same view through the [popup contract](canvas_popup_contract.md). Closing the mirror retires only that presentation. |

Studio actions, picking, plots and shortcuts follow the displayed view.
Retain each view's panel choices, drafts and playback position. Clear
transient hover and release gestures on switch. Test tab overflow, keyboard
navigation, fullscreen, docked and detached Studio, focus return and both
light and dark backgrounds. Keep tab navigation distinct from Movie's
internal tabs. Reserve simultaneous comparison and camera linking for the
[comparison work](pending_proposals/post_1.0/multiview_split_screen.md).

### Jupyter and desktop

In Jupyter, the first display of an unowned view provides the area where
Studio can add tabs. Displaying an already owned `view` in another cell
pins that output to the named view. Displaying `viewer` follows the
collection's active tab. Two displays of the same visualizer share its active choice.
An independent visualizer in another cell has its own choice. Route actions
and acknowledgements through the output that initiated them. A browser
window remains connected to its kernel.

In standalone Qt, one window presents a visualizer. Reuse the application
and GUI thread for another window. Maintain the same Python operations
and tab semantics across hosts. Verify native page, profile and bridge
retirement when moving or closing a tab. Restrict moves to compatible live
hosts. Use saved files for transfer across processes or kernels. Keep the
[standalone support level](standalone_direction.md) and embedded clients'
existing transport and security policies.

## Lifetime and work in progress

| Event | Proposed outcome |
| --- | --- |
| Switch tabs | Retain the scene, camera, frame, selections, history and drafts. Pause hidden interactive playback when its last visible presentation disappears. |
| Clear a cell output | Retire that output and its dependent endpoints. Other displays and reachable Python objects survive. |
| Close a tab | Remove membership and release unneeded graphics resources. A Python reference can still inspect or reattach the view. The last tab returns an open visualizer to a fresh welcome view. |
| Close the visualizer | Retire its presentations, detach its members and avoid creating another welcome view. Prompt before discarding unsaved work in the desktop application. |
| Call `view.close()` | Retire that view explicitly, cancel its pending visual requests, detach it everywhere and release resources. Repeated close is safe. Other presented results survive. |
| Restart the kernel | Revoke old endpoints. Recover from saved state with fresh runtime identities. |

The current result **Close view** action closes the underlying object.
Changing the tab close action to removal needs explicit UI wording and
lifecycle tests. Audit the strong result registry, panel callbacks, widget
registry and native owners. When only internal bookkeeping references
remain, unowned results must be collectible. Track weak references and
actual disposal independently. Avoid inferring user intent from Python
reference counts.

Bind each request to its originating view, applicable molecular and scene
revisions, presentation and request ID. Preserve the existing
[transport ownership](transport_state_ownership.md) and
[message routing](runtime_message_router.md). The current wire
`viewer_id` identifies a live view. Give collection membership its own
identity so a tab switch cannot redirect a late message.

If an operation starts on A and finishes while B is active, deliver the
result to A or offer its independent result without stealing focus. Check
revision validity before applying edits. If the original presentation
vanishes, cancel its capture or retain a completed independent result for
explicit recovery. Retry presentation without repeating the calculation.
Test late and duplicate replies, source replacement, blocked popups, close
during preparation and failure after a window opens. Apply the same rule
to Movie, PNG, work files, plots and Blender jobs.

## Rendering and molecular storage

Target one active interactive renderer per visible area. A second visible
output or a synchronized window has its own cost. Measure idle contexts,
background rendering and retained buffers as well as the visible draw.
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
older files. Review how to persist the new view title and provenance
while keeping the title independent of the scientific source label.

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

Define how empty and shape-only views use a scene document before shipping
project saving. Reject any unrepresentable view with its title and reason.
Freeze the membership and participating revisions for the save. Refuse
incoherent snapshots, write atomically and preserve the previous file on
failure. Check relative paths, duplicate members, versions, integrity and
references before publishing the recovered collection. Opening a project
twice creates independent live identities. Exclude live handles, processes,
credentials and executable actions. Recovery must work offline without
the original input paths or Blender installed. Evaluate archive
deduplication separately from sharing mutable data in memory.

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
   Refresh the consumer inventory, including BindingMT, before the change.
   Arrange owner checks for discovery, dimensions, result presentation and
   embedded transport. Preserve the ability to supply an existing view.
4. **Switch on verified revisions.** Exercise imports in both orders,
   `msm.get_form`, selection, extraction, conversion, `msm.view`, session
   recovery and add-on startup. Verify that a visualizer cannot be
   mistaken for a molecular form. Record compatible revisions, dependency
   floors and the previous working pair. Keep the working pair available
   if any receiving check fails. Review [API classifications](../devtools/public_api_stability.json)
   and regenerate inventories only after reviewing the changes.

## Decisions for review

All rows are proposals. Record the chosen option, rationale and affected
contracts here when the maintainer decides.

| Decision | Recommended starting point | What could change the choice |
| --- | --- | --- |
| Ownership | One visualizer per view at most, with explicit transfer and synchronized mirrors. | A concrete use case for independent control of the same scene in two collections. |
| Creation | Detached `View`, implicit first display, explicit `Viewer` for composition. Keep `new_view`. | Check `View(molsys)` and `Viewer(molsys)` against lists of complementary molecular forms, multiple sources and collections of views. |
| Lifetime | Tab removal preserves Python references. Only explicit view close is terminal. | Verify recovery after output deletion and collection of abandoned results, including implicit visualizers. |
| Rendering | Compare bounded reuse with both alternatives before choosing a default. | Measured switch latency, resource limits and scene fidelity on real hosts. |
| Persistence | Target project recovery alongside single-view MSV for 1.0. | Agree format, empty-scene policy, cost and inclusion in the release before publishing an API. |
| Molecular sharing | Independent storage first. Investigate copy-on-write with MolSysMT. | A verified provider contract covering mutations and aliases. |
| Compatibility | Rename the class with clients in one coordinated transition. | Confirm the module path, form key, client revisions and migration order. |

## Delivery sequence

| Phase | Work and evidence needed to exit |
| --- | --- |
| 0 · Scope and baseline | Decide the rows above, identify owners and scoped issues, and record the current 181L behaviour and performance before changes. Separate accepted 1.0 work from later experiments. |
| 1 · Separate scene and display | Separate widget, transport and native resource lifetimes from the scene. Demonstrate Python-only use, explicit rendering and clean failure. Audit callers of `view.widget`, `show()` and `set_dimensions()`. |
| 2 · Public objects and migration | Implement membership, naming, activation, removal and transfer through Python. Exercise the [coordinated rename](#coordinated-rename) with clients before integration. |
| 3 · Renderer experiment | Compare the three strategies on real Mol*. Select a resource budget and demonstrate correct recovery after eviction, context loss and hidden edits. |
| 4 · Jupyter and Studio | Route the existing presentation service through the collection. Verify the tab strip, independent outputs, popup fallback, keyboard use, add-on results and late replies in a real kernel. |
| 5 · Standalone and embedding | Repeat the same actions in visible Qt. Confirm native disposal, transport isolation and a client embedding. Keep the existing distinction between core and experimental hosts. |
| 6 · Portable work | Verify old MSV files, view titles and provenance. If admitted, recover a relocated project and reject incomplete or corrupted saves without losing existing work. |
| 7 · Review and handoff | Repeat affected human and installed checks. Update the owning contracts, public reference, tutorials, migration notes and [candidate checklist](checkpoints.md#candidate-acceptance-checklist) for the approved scope. |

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
   If project recovery is in scope, reopen a relocated project and verify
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

Extend the existing [lifetime](../tests/test_view_lifecycle.py),
[Jupyter](../tests/_jupyter_widget_lifecycle.py),
[Qt](../tests/test_qt_presentations.py), [Movie](../tests/test_movie_async_ownership.py),
[capture](../tests/test_studio_live_capture.py) and
[session](../tests/test_session_bundle.py) checks. Reuse the
[physical GPU measurements](performance/181l_interaction_20261215.md)
and [shared data inventory](development_data.md). Record exact source or
installed inputs, runtime, host, GPU and results for each run. Keep human
observations, source tests and installed-pair qualification distinct.
