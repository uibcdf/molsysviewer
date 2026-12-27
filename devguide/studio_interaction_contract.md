# Studio interaction contract

## Product boundary

Apply [core visualization and add-on ownership](core_and_addon_boundary.md).
Native Studio organizes visual intent, scene objects and exploration. A
qualified visual operation may request a scientific calculation, including the
existing Interactions route. Additional molecular editing/preparation and
general analysis tools belong to add-on/scientific interfaces. User intent and
effects determine placement; a drawable output alone does not make a specialized
workflow core.

Studio presents the native scene domains; optional domain extensions use the
Add-ons surface. MolSysMT is the required scientific backend. In compatible
source checkouts, its experimental tools add-on uses
`molsysviewer_molsysmt.tools` to provide selected Studio tools and the
`view.addons.molsysmt` Python namespace. The
[receiving contract](molsysmt_addon_receiving_contract.md) tracks the implemented
scope and pending installed qualification.

Automatic discovery skips the retired `molsysviewer_molsysmt` root entry point
before import. Explicit registration of the root module directs callers to
`molsysviewer_molsysmt.tools`. Legacy `remove_selection`
does not mutate atoms or clear the active selection. Molecular editing remains
with the scientific owner and the existing explicit system-edit/loading contracts.

## Card and navigation

Load is the first default Studio section for live Python-backed views. It owns
the single persistent molecular-loading form: one source or several independent
systems, complementary topology/coordinate files and explicit add/replace/append
operations. System owns loaded-system hierarchy, sequence and inspection.
Empty views start in Load; successful correlated GUI loading opens System if
the user is still in Load. Errors keep Load and its draft. Explicit navigation
and frame/hierarchy updates preserve the chosen section, so shape-only/addon
workflows remain available before loading molecules. Browser-only exports omit
Python-backed Load. Legacy tab orders gain Load before System; subsequent
deliberate ordering remains window-local. The Python API is unchanged (#265).

System applies the data, collapse state, selection, context, labels and
marks together when it receives a local or relayed hierarchy. Selection
and context changes update the existing residue buttons. They preserve
keyboard focus and keep the active selection distinct from the context
target. [Browser checks and measurements](performance/hp35_studio_20261216.md#selection-and-context)
cover these updates and the return to Studio from a detached panel.
The docked and floating shells allocate the remaining height to the
content. Each chain clips its paint to the existing scroll area. Keep
the counter accurate as the selection changes and preserve the chain
viewport through a resize. See the [layout comparison](performance/hp35_layout_20261216.md#layout-controls).
The group index belongs to the mounted buttons. Retire it on rebuild
or disposal. A selection key may identify multiple occurrences. Keep
all of them consistent when updating a selection or context highlight.

Dock animation starts at the current inset, including on reversal.
An animation timestamp before the start must leave the canvas unchanged.
Keep the host, Mol* surface and work plane aligned through intermediate
sizes and apply pixel scaling to the backing store. Opening Studio must
preserve the displayed frame, camera pose and point coordinates. See the
[resize checks](performance/hp35_resize_20261216.md).

The hierarchy may outlive the displayed trajectory frame. Keep source
atom indices on the buttons. Resolve hover, double-click focus and the
context target against the controller's current Mol* structure at the
time of the action, just as for selection. A relayed hierarchy carries
no local 3D structure. The [pointer comparison](performance/hp35_hover_20261216.md)
checks both orders of selection after a seek. Each chain keeps its own
hit testing boundary without changing coordinates or hiding other groups.
Dispose of the welcome card with its controller so a reused host accepts
pointer input in the new viewer.

[Studio controls](performance/hp35_open_20261216.md#retained-memory)
share listeners within each chain. Bind actions to mounted controls
and retire them on a rebuild. A click on nested text addresses its
button. A badge owns its annotation action. Moving within one button
keeps the same hover. A drag suppresses the ensuing pointer click
without suppressing keyboard activation. Keep the full hierarchy
available through a dock transition.

Load uses a scrollable editor with a fixed action/result footer. The initial
source and action remain reachable at the default 480 px notebook height and
minimum desktop geometry. Per-source Options retain labels, atom/frame filters
and disclosure state; defaults stay all atoms and frame 0. The action label
states Load/Add/Replace/Append and Enter submits the form. Append is unavailable
without a system or for several independent sources. Pairing is offered for
independent multi-structure inputs and remains an explicit scientific choice.

Browse fills source drafts without loading or reading molecular contents.
Jupyter uses private, read-only Python-host directory requests; each page retains
at most 80 entries plus one lookahead during a directory scan. This is not a
universal memory bound: selected paths and other GUI state retain their own
scope. Hidden files, parent/manual navigation, paging and multiple selection
are available. Browser-local upload is not implemented by this action. Qt owns
a native multi-file dialog through a private callback that is cleared at host
close. Replies are correlated to the requesting picker and excluded from popup
replay. Cancel/Escape and stale replies do not change molecular data or drafts;
picker focus owns Escape before Studio/fullscreen shortcuts (#286/#287).

New floating Studio shells start with background unlocked, so gestures outside
the card can rotate the molecular canvas. An explicitly inherited lock state
and a deliberate user lock survive hiding/reopening the same panel; this is
an initial default, not a forced unlock on each display. Lock/Dock choices
remain window-local (`uibcdf/molsysviewer#252`).

Floating Studio starts at 86% of its own host's width and 88% of its height,
capped at 1200×940 px, with 10 px horizontal clearance and at least
48 px vertical clearance (72 px when its own host is fullscreen) for canvas
controls. On tiny hosts, reserved vertical clearance is limited to 20% per
side. This rule uses actual canvas geometry in embedded, fullscreen and external
canvases. Untouched default
bounds follow host resizing. Deliberate drag/resize opts into manual geometry:
lock, close/reopen, minimize/restore and Dock/Float preserve those bounds;
host resizing clamps them instead of resetting or enlarging them. The shell
and independent-window default consume `ui/floating-panel-layout.ts`; window
chrome, minimum window size and screen limits remain popup concerns. A panel-only
Studio fills its own window. Displaying a non-minimized card never restores
an older height (`uibcdf/molsysviewer#255`).

The opacity button cycles whole-card opacity levels 0.98, 0.90, 0.80,
starting at 0.98. Earlier trial values are retained only as historical evidence.
Floating and docked cards retain the fixed background
`rgba(18,18,22,0.92)`; text and controls participate in the card's transparency.
The selected opacity survives local layout transitions. Panel-only Studio keeps
its opaque backing. The background-only alternative was rejected at human retest
and reverted at Diego's request (`uibcdf/molsysviewer#254`).

Disposal disconnects host/panel observers and active global drag listeners.

Below 480 px of card body width, an owned native selector replaces the sidebar.
Wide cards use the sidebar. Both layouts select the same section/workspace;
Studio's selector follows persisted/reordered tab order and includes Settings.
The compact layout must preserve room for the editor. Hidden workspaces retain
their last layout until measurable.

Native switches, checkbox labels, row actions and form names carry keyboard
semantics. Focus is visible. Settings re-rendering preserves focused switch
activation. These requirements do not constitute a complete accessibility
certification of Mol* or arbitrary external addon content.

Shared panel re-rendering restores focus for named selects and checkboxes while
keeping their values from the canonical projection. Text edits retain their
draft/caret behavior. Accessible-name selectors escape quotes and backslashes.

## Interactions

Interactions retains its experimental notice. Saved sets are readable without
opening the creation form. Opening a form does not compute. Calculation scope
and display scope remain independent. Restricted atom calculation exposes its
selection controls; the structure field explains `current`, `all` and explicit
indices. Optional representation identifiers and scientific metadata use
disclosures; inspection retains participant identities, measurements and units.

Keep a live interaction edit across frame changes and display filters, including
frames with zero matches. When the set disappears, its analysis changes or the
molecular system is replaced, discard its edit fields and staged atom selections.
Reusing a tag in another system does not transfer the edit.

## Movie

Connected Studio's experimental Movie section delegates Timeline, Preview and
Export to the same `view.movie` model/API. The
[Movie contract](movie_timeline_design.md#studio-authoring-first-m2-slice)
owns revision-checked drafts, bounded editor pages, authenticated canvas
selection, host-loop jobs and lifecycle cancellation. Live actions require
the advertised renderer and integrated async host; the ordinary Qt host has
not qualified that route. Static exports do not offer Python authoring.
Movie export writes to the Python-session path and retains its explicit
overwrite/overlay policy; it does not imply a browser download or a portable
interactive presentation. The active #320 plan retains those remaining tasks.

## Export delivery

PNG dimensions derive from the renderer drawing buffer and the requested scale,
rounded exactly like the image exporter. `figure_background` projects the actual
recipe background; `figure_variants` retains its publication catalogue meaning.

**Lighting** starts on Standard unless the figure carries
`figure_illumination`. Selecting Progressive requests 64 SSGI iterations
with denoising. Subsequent changes keep the scale and background independent.
The [browser download test](../molsysviewer/js/tests/e2e/studio-illumination.e2e.ts)
checks both Studio paths. Completed iterations reach the requesting panel
without retiring the request or extending its deadline. A lit download
requires confirmation of the entire recipe. The initiating browser writes
the same PNG iTXt record as Python. Cancellation, unsupported capabilities
and missing confirmation produce no file. A saved HTML view can replay its
option. Editing it needs Python. Remote worker downloads reject SSGI.

Native Studio HTML export sends a request-specific transient `html_export_ready`
reply using the existing self-contained exporter. Only the requesting controller
downloads it; duplicate/shared replies do not download again. The reply bypasses
the structure stream and is excluded from popup replay storage. Ordinary Python
file export and remote URL delivery retain their contracts. HTML scene editing
requires live Python authority; standalone Qt remains experimental.

## Guards and boundaries

A detached Studio panel is a UI owner, not a molecular image renderer. The
widget host binds PNG export to the canvas from which that panel was opened,
including a canvas popup. The requester receives the result; a missing or
closed origin fails explicitly rather than substituting another canvas.
Cancellation, endpoint closure and deadlines retire the corresponding request,
and late replies cannot start a download. The hidden panel loop stays stopped.
Static HTML and Qt retain ordinary canvas PNG export; they do not advertise
this Python-widget panel-detachment capability. The Python image API retains
its existing contract. The resolved routing and native-image readiness boundaries are tracked in
#380 and #382, separately from covering qualification. PNG/Movie rendering
waits for the actual SMAA lookup uploads; 1 x 1 placeholders do not establish
readiness. A bounded, cancelable failure preserves the requested quality.

`molsysviewer/js/tests/e2e/studio-usability.e2e.ts` uses real pentalanine,
all-structure native hbonds, Python action replies and Chromium/Mol*. It checks
downloaded PNG bytes/alpha, actual browser HTML delivery, compact navigation,
keyboard controls, floating bounds and disposal. Controls reveal and smooth
whole-group fading retain their separate `controls-visibility.e2e.ts` guard.
`tests/test_addons.py` guards legacy refusal and native calculations.
Source validation does not qualify a frozen installed artifact or authorize
publication. The next version is agreed as 0.25.0 but remains unfrozen.

## Saved-list and creation tools (second review)

`ListSearch` owns local search state. `SavedListTools` owns native row filtering,
independent marks, exact-target deletion confirmation and correlated batch
feedback. Every native saved domain uses the tool. Searching/marking sends no
molecular action. Search changes retain marks, including filtered targets;
projection removes marks for missing targets. The optional management disclosure
keeps bulk controls out of the ordinary reading flow. Stored scientific analyses
and the Add-ons manager use the same local search primitive. Search metadata
belongs to each domain and excludes action-button captions.

`batch_scene_objects` validates the complete current target list and supported
operation before changing anything. `SceneHistory._atomic_operation` groups
existing owner operations into one undo step and restores the scene on failure.
Selections offer deletion; layers offer show/hide/ungroup for user layers only;
other saved domains offer show/hide/delete. Set deletion preserves named analyses;
layer ungroup preserves members. No new scientific computation belongs here.

Shapes creation returns transient `studio_action_result` feedback to the matching
request only. Draft/anchors clear only on Python success. Missing anchors and
invalid geometry fail explicitly, without a scene mutation. Links/arrows use
unique atoms' geometric centers at `view.player.index`, in nm, and explicitly
convert to the Å wire format. These are fixed snapshots. Atom-anchored spheres
retain their existing moving-anchor behavior. Pocket surfaces require staged
atoms; ring geometry is a supplied-geometry guide, not an aromaticity detector.
The nine advanced examples execute through real public digested Python APIs.

`PanelDisclosures` persists deliberate creation/advanced disclosure choices;
initial defaults adapt when canonical saved items first arrive. Contextual
creation deliberately opens its form. `EditorDrafts` retains secondary text
fields keyed by object/control while their canonical value is unchanged;
cancellation, deletion and canonical replacement discard stale drafts. Target
reconciliation runs on canonical projections even for a hidden panel; Undo must
not resurrect a deleted object's old editor. Measurement and layer creation
names are model state, so they survive switching tabs while unfocused.
Saved-selection editors own their open state and value separately from DOM
nodes. BasePanel restores focus/caret and never blurs a live annotation editor
merely because it repaints. Icon actions and fields have accessible names.

Annotation cleanup checks the current Mol* transform before each sequential
removal. A structure rebuild can already have removed a label and its ghost
parent. Missing references are skipped; errors removing existing references
still propagate. History restoration must recover actual annotation cells.

PNG dimension notifications update the readout in place, preserving a download
button held between pointer-down/up. Export reports rendering, actual download
initiation or a renderer error. The browser guard observes rendering completion
separately from file delivery, preserving the requested PNG dimensions,
transparency and rendering quality. The passing exact-source core run and the
historical timeout are recorded in [the Studio review](studio_review_20261009.md)
and its receipt; this source validation does not qualify a future packaged
candidate.

`studio-list-workflows.e2e.ts` is registered in the normal core lane. It uses
pentalanine, real Python replies and Mol*/Chromium for creation failure/recovery,
filter/mark independence, atomic visibility/undo, drafts and deletion semantics.
The bounded selector profile in `tests/test_reporting_protocol.py` verifies
registration/build routing; it does not prove scientific correctness itself.

## Creation completion and scientific deletion (final review)

`CreationFeedback` owns correlated creation state for Measures, Annotations and
Layers. Submitting keeps the draft and staged participants, disables creation
controls while pending, and clears the draft only on the matching successful
`studio_action_result`. Failure keeps the draft and shows an inline error;
unrelated or stale results cannot complete the request. The dispatcher assigns
the owning domain rather than trusting a caller-supplied creation domain.

`create_layer` carries initial members in the same request. Every tag and member
is resolved before mutation. Existing owner operations run inside one scene
history boundary, so failure rolls back and one Undo restores the whole creation.
The consumer must not send independent membership requests after creation.

Regions owns the new-region name as model state, including while unfocused or
hidden during canonical projections. A successful creation reply or Escape clears it.
Annotation coordinate anchors require three finite numeric fields in nm. Empty
fields stay invalid across repaints; explicit zero remains valid. Python validates
the same numeric boundary before mutating the scene; the existing nm-to-Å
conversion is independent of the session standard unit.

Regions, active-selection saving, saved-selection conversion/rename and Add-ons
registration also retain their drafts until a matching reply. Add-on import errors
still enter discovery diagnostics and now return a failed correlated result.
Cross-domain saved-selection editors consume only their own request identities.

Studio replacement sends one creation/rename request with an explicit overwrite
intent. Existing owner operations run within one history boundary; failure restores
the old complete scene and its Redo, and one Undo/Redo recovers both versions.
Public saved-selection mutations own scene history. Same-system state restoration
preserves selection levels, descriptors and recipes instead of defaulting to groups.

Canvas/panel snapshots carry loaded-system and active-selection metadata for
Annotations, Measures and clipping sections, together with measurement settings.
An exported page keeps readable scene projections but has no Python authority:
unavailable form actions report that requirement, retain drafts and leave pending
state immediately. Its Interactions backend is unavailable for calculation or
inspection; local camera reset and PNG downloads remain usable.

Deleting a stored scientific analysis is separate from deleting a visual set.
Studio first asks for explicit confirmation naming the analysis and stating that
the operation cannot be undone and clears all scene Undo/Redo history. Cancel
sends no request. Filtering does not change the captured target; analyses with
visual references cannot be deleted. Completion/errors use a correlated result,
and pending deletion cannot be submitted again. This does not change the public
Python deletion contract or the experimental scientific classification.

## Work files and cross-surface focus (#223–#225)

Live annotation Focus dispatches the tagged object to `Annotation.focus()`;
its current coordinates and units remain owned by that object. Broken anchors
are unavailable. Exported HTML retains existing local atom-centroid focus;
coordinate-anchor focus explains its need for live Python authority.
Interaction visibility reads Visible/Hidden/Hidden by layer; the visible-set
count respects the layer. Evaluated coverage and zero observations remain
independent scientific statuses, not consequences of Show/Hide.

`WorkFileControls` owns a persistent path/format/overwrite draft in Export.
It reuses `studio_action_result` with domain `export`, matching request and
action before unlocking controls. Replies are transient and not replayed.
State and session saves use the same capture and persistence services as
Python. State restore calls `view.load_state`. Session restore shares
the MSV reader and scene validation with the Python session loaders.
The filesystem is explicitly the Python host, never the browser filesystem;
large session bytes stay off the widget transport. A restore requires explicit
confirmation, replaces the scene and clears history; session restore also
replaces the system. An existing save destination requires explicit overwrite.
Owners retain their atomic-write/prevalidation contracts. This overwrite check
is an interactive guard, not a lock against concurrent external writers.
State restoration requires a loaded matching system, preserving the owner's
identity warning contract. Session files remain experimental and unbounded in
size. Hosts without Python authority disable both file workflows.

### Opening a system or session

In a live notebook or Qt panel, an initial load, independent replacement
or MSV restore stages data apart from the committed `View`. Two shared
readers let the next request start while a cancelled native call finishes.
The owning loop checks the destination again before applying the candidate.
Composition into a loaded system and trajectory append depend on the live
axes and stay synchronous. Offline Python dispatch also remains synchronous.

Only the requesting panel sees `opening_progress` and can send
`cancel_opening` for that request ID, endpoint and canvas mount.
**Cancel opening** becomes available on progress and disappears at
`checking_scene`, when validation and installation run synchronously.
Only a matching `system_load_result` or `studio_action_result` ends the
request. Progress and verdicts stay out of replay. A newer opening,
conflicting scene edit, reset or loss of the requester prevents late
installation. Once installed, ordinary structure delivery and drawing
have their own lifetimes. See the [opening controls](../tests/test_async_opening.py).

Native folded examples cover loading interpretation, structure calculation
versus display coverage, participant modes, fixed versus moving shape anchors,
units and file contents. Help disclosure state and work-file drafts survive
canonical projections and section changes. The [Copy Python inventory](pending_proposals/post_1.0/studio_copy_python.md)
lists operations whose Python owners can reproduce their accepted state.
Camera, comparison and figure copies require an explicit capture on the
originating canvas. Check the saved revision before copying a comparison,
interaction filter or Movie timeline. The requester's panel receives the
result or a reason for refusal.

Guards: `tests/test_studio_work_persistence.py`, the coordinate-focus/draft tests
in `molsysviewer/js/tests/unit/group-panel.test.ts` and the real file, focus,
layer visibility and exported-host workflows in `studio-usability.e2e.ts`.

The optional `figure` field in state version 2 stores `preset`, finite positive
`scale`, `background` and optional `illumination` for `set_figure_spec`.
Export-only pixel dimensions and camera overrides stay outside it.
Import validates it before mutation and restores through that owner.
An ordinary recipe clears prior lighting. Python copy, the embedded and
detached panels and HTML replay use the same saved choice.
Legacy states without the field remain accepted and leave an existing recipe
unchanged. Changing Whole's representation preserves figure controls; explicit
viewer reset still clears them. `tests/test_workbench_figure_state.py` and the
real Studio file/PNG workflow guard `uibcdf/molsysviewer#227`.
