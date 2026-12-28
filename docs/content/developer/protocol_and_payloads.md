# Protocol and payloads (Python ↔ TypeScript)

Use this page as the source of truth for the Python ↔ TypeScript boundary.
These contracts are stability-critical.

## Source and rendering indices

Atom indices in Python and molecular/scene messages are positions in the current
MolSys source axis. IDs remain labels. Mol* can sort atomic rows into its own
group and chain hierarchy, so a model element index is not necessarily that
source position. Noncontiguous group membership and declared atom permutations
are valid inputs; do not silently sort the molecular system to avoid a map.

Use `js/src/plugin/atom-indices.ts` at rendering boundaries. Map source atom
references into model locations for selection, regions, measures, annotations
and atom-based shapes; map picked locations back to source positions before
emitting events or indexing source metadata/colors. Explicit native group/chain
index columns retain their positional meaning. Legacy inputs without those
columns keep their established rendering-hierarchy behavior; author labels do
not become native indices.

The lazy inverse belongs to the shared atomic hierarchy and does not copy a
trajectory or allocate a map per structure. Mol* already maps coordinates and
stored index-pair bonds, and the partial-coordinate handler already applies its
inverse. Do not apply those permutations twice. The core source-atom-indices
browser scenario checks real contiguous/permuted pentalanine, three structures
and recovered sessions. Its explicit pytest receiving guard is
`tests/test_source_atom_indices.py`.

## Editing the comparison reference

An independent reference keeps a partial one-to-one list of
`[primary_index, reference_index]` pairs in `reference.atom_pairs`.
Both indices use their respective loaded source axes. An unmatched
right pick stays local. A left selection marks only mapped partners.
The axes can differ in size and order, even for two copies of the same chain.

Studio sends `update_structure_comparison` with a request ID, the displayed
`comparison_revision`, a representation and a replacement list of
`reference_atom_pairs`. Python rejects stale edits and checks both axes
before changing the scene. A successful update sends the complete
`set_trajectory_comparison` message. The separate `studio_action_result`
correlates the editor response with the request.

The optional live hint `reuse_reference_revision` identifies the previous
draw when the frozen payload and representation are unchanged. A canvas
can reuse geometry only for that revision, primary load, frame and style.
Fresh mounts and other revisions build the reference from the full payload.
The hint stays out of saved state.

MSV, MSVP and HTML retain the frozen payload and the two source axes.
A validated old-to-new atom map changes only the primary column of
`atom_pairs` and the recorded `primary_identity`. A frame map on the primary
does not renumber an independent reference. The project change summary
counts motion of either camera as a camera edit.

The static runtime draws both panes before declaring the page ready.
It exposes coverage and local selection without Python authority. A
pose containing just position, target and up needs clipping bounds
from the committed reference geometry. Respect explicit clipping radii.
On a live host, an unchanged `set_active_selection` projection refreshes
the local marks while preserving the side of the original pick.
Single-viewport PNG requests return `COMPARISON_IMAGE_UNSUPPORTED`
in the browser. Python rejects the same request before rendering.

## Renderer-owned frame queries

`request_interaction_frame` uses a renderer-local integer `request_id`. The
authenticated widget or live Qt host stamps `_query_endpoint_id` from the
actual originating canvas, overriding any domain-payload value. Python accepts
the primary or a registered open canvas, then targets both
`set_interaction_frame` and `interaction_frame_complete` to that requester.
Failures use the same destination. A legacy request without this private field
belongs to the primary. The IDs do not identify a query across renderers.

The live Qt host reports authenticated `popup_endpoint_opened` and
`popup_endpoint_closed` lifetime events; widgets retain registration through
their canonical popup snapshot request. Closed, unknown and panel-only
endpoints cannot request graphical interaction frames. Detached Studio consumes
authority summaries without requesting invisible geometry. Actual interaction
edits remain scene-wide projections; requester isolation only scopes query
answers. A targeted reply is relayed to its owner instead of entering the
primary canvas or its replay log. These internal transport fields are not a
new public Python API or a visual-state-capture stability declaration.

`request_dynamic_region_evaluation` uses the same owner stamp and returns a
complete membership for each evaluated region, including unchanged and empty
selections. New requests carry a local monotonically increasing `request_id`;
replies match both ID and frame. Obsolete replies may release their own query
without changing another frame's atoms. Model/coordinate and region-lifetime
changes retire pending IDs. Uncorrelated managed scene projections apply only
at their actual current frame. A budget-triggered freeze is a separate shared
static-scene change: its warning carries the complete frozen `atom_indices`
for every renderer, independently of each local trajectory frame.

Frame-query consumers allow at most two outstanding requests per family and
renderer. This overlaps an older answer with the current frame; further desired
frames coalesce to the latest frame instead of accumulating trajectory-wide
requests. Completion retires only its own request, and an obsolete completion
does not restart an already satisfied current frame. This internal scheduling
bound does not establish moving-capture availability or a universal memory bound.

`trajectory_frame_changed.box_display` confirms an already applied native cell.
After validating its definition revision and index, Python updates its canonical
cell/shape records without sending that geometry back to the renderers.
Duplicate feedback is idempotent. Explicit Python seeks and box/style changes
retain normal projection, as does the legacy feedback path without a resolved
cell declaration.

## ViewerMessage protocol

All Python → frontend operations are JSON-like dictionaries.
They include an `op` field and additional fields depending on the operation.

Contract view

- TypeScript: `molsysviewer/js/src/messages/viewer-messages.ts` (`ViewerMessage` union type)

Guidelines

- Do not rename an `op` without a versioned migration.
- Keep option keys consistent with the TS types.
- Prefer additive changes to preserve backward compatibility.

`clear_all` normally declares an empty session and restores Welcome. A prepared
system rebuild or replacement adds `awaiting_structure: true`: the canvas is
cleared while Welcome stays hidden until the following load succeeds or fails.
Loader cleanup releases this state, including failed array-native decoding.
Panel-only endpoints never show Welcome. Empty-state detection reads the
actual Mol* structure hierarchy, rather than cached references to deleted nodes.

The live widget's synced `has_molecular_system` boolean declares that Python has
prepared a molecular load. It does not carry coordinates or certify frontend
rendering. `initial_messages` can be empty because the molecular data is delivered
only after `ready`; the boolean lets a newly attached controller keep Welcome
hidden throughout its setup and that handshake. Molecular projection/replay sets
the hint, and resetting the Python view clears it. Initial replay messages also
declare molecular intent when present. The controller enters the existing pending
load state before panel setup and releases it on loader success/failure or an
explicit clear. A genuinely empty widget retains Welcome without an artificial
delay. These rules also apply when rebuilding an endpoint from the same Python view.

Region enablement uses `set_region_enabled` with `tag` and boolean `enabled`.
`create_region` accepts optional `enabled` (default true); Python creation and
snapshot messages include false for suspended regions. Region summaries carry
both `enabled` and `hidden`, and Studio forwards `toggle_region_enabled` through
the existing `interaction_context_action` event to Python. Hide masks Whole
and hides own representations while enabled; disabling releases that region's
Whole/color effects while retaining its hidden request. State-v2 region records
save both booleans. See {doc}`regions_layers` for scope and overlapping regions.

## MolSys payload schema (Python → JS)

When loading MolSysMT-native systems, Python sends a stable payload:

- top-level `atoms` object
- top-level `structures` list
- each structure:
  - `coordinates` in Å
  - optional `box` as three vectors in Å
  - optional `time`

Atom vocabulary at this boundary deliberately follows the Mol*/mmCIF builder where needed.
In particular, MolSysSuite `group_id` / `group_name` are serialized as `residue_id` /
`residue_name` because TypeScript maps them to `atom_site.label_seq_id`,
`atom_site.auth_seq_id`, `atom_site.label_comp_id`, and `atom_site.auth_comp_id`.
This is a wire-format translation only: Python APIs and JS interaction events keep using
MolSysSuite `group_*` vocabulary. Do not rename these payload fields to `group_*` without
changing the Mol* atom_site construction contract.

Do not reintroduce legacy names such as `positions` or `frames`.

`atoms.atom_name` and `atoms.element_symbol` contain a string or JSON
`null` at each atom index. A supplied `"nan"` or `""` stays a string.
JSON and the array transport agree, including the optional typed
topology where a null column denotes all missing values. When building
the Mol* atom table, the renderer uses `A` followed by the one-based
source row for a missing name and `X` for an unknown element. For null
entries, pick metadata omits the corresponding `atom_name` or `element`.
Use the zero-based `atom_index` for correspondence, even if Mol* sorts
the rows. Older exports that already contain the string `"nan"` cannot
recover the original distinction. Regenerate them from the original
system with the matching runtime.

The additive `atoms.unassigned_scope_atoms` declaration preserves native group
and chain membership before rendering defaults. Each level is `"all"` when no
atom has membership, an empty list when all do, or a list of unassigned atom
indices for a partial topology. JSON and array-native encoders share this
declaration. Mol* model source data retains it, and hierarchy projections carry
the derived `available_scopes` to panel-only hosts. Group/Chain menu actions and
composer options are disabled when none of the target atoms has membership.
Legacy payloads without this declaration retain backend validation; missing
metadata is unknown, not proof of membership. The declaration is a UI hint,
never authority to bypass Python scope resolution.

For systems with terminal caps, both encoders send the optional
`atoms.entity_types` table once per topology. Use each atom's native
`entity_index` to look up its MolSysMT type. Entity IDs are labels and
the row order in Mol* can differ. When one label maps unambiguously to
a peptide or protein with both a terminal cap and an amino acid, the
browser supplies Mol* with a polymer entity including the caps. This
prevents an initial ACE group from determining the entire entity's type.
Other labels, missing assignments and older payloads without the table
keep the native Mol* classification.

The automatic style still depends on structure size. A short peptide
can appear as balls and sticks while HP35 appears as a cartoon.
Both keep their full polymer membership. An explicit representation
in a saved scene takes precedence over the opening style.

The static payload reads covalent bonds from the native `ChemicalStates`
reference state, independently of `Topology`. It does not infer bonds from
coordinates or choose state zero when the reference is ambiguous. An absent
chemical domain or a collection with no states contributes no explicit bond
array; an empty array is not evidence of complete chemical knowledge. Existing
native completeness and structure-to-state associations remain unchanged.
This static projection does not implement per-structure chemical-state switching.

Programmatic active selection retains its ordered, deduplicated atom indices.
Unknown memberships and unavailable hierarchy levels contribute no group,
component, chain, molecule or entity metadata indices. Rendering defaults do not
become native memberships. See the source receiving contract in
[MolSysViewer #269](https://github.com/uibcdf/molsysviewer/issues/269).

## Partial coordinate edits

`partial_coordinates_update` contains explicit `atom_indices` and
`structure_indices`, `coordinates` shaped `(structures, atoms, 3)`, and
`coordinate_unit: "angstrom"`. The frontend validates the complete message before replacing
native trajectory models. A new conformation identity causes Mol* to rebuild
geometry; edited offscreen structures are updated before later playback.
The acknowledgement follows application of the update.

Python invalidates derived interaction occurrences on the edited structures
and refreshes its molecular projection. A pending native transfer is superseded
so an old buffer cannot later overwrite the edit.

## JS → Python events

The widget emits events back to Python via `widget.on_msg`.
These events keep Python registries consistent with the Mol* state tree.

Common events

- `ready`: frontend initialized; Python flushes queued messages.
- `region_ack` / `region_deleted`
- `layer_ack` / `layer_deleted`
- `registry_cleared`
- `interaction_hover` / `interaction_click`
- `js_log` (debug only)

Interaction payloads

- first slice is intentionally atom-centric and minimal
- structure picks emit:
  - `event`
  - `kind: "structure"`
  - `atom_indices`
- empty canvas hover/click emits:
  - `event`
  - `kind: "empty"`

## Tags and registries

Tags are the common namespace across:

- regions (structural subsets),
- layers (non-structural visuals),
- shapes/overlays (registered under layer tags).

Tag semantics must remain stable.
See {doc}`regions_layers` for user-visible rules.

## Studio exports

Copy Python uses the accepted Python object, identified by tag for a
saved row. The live requests `copy_active_selection_python`,
`copy_saved_selection_python`, `copy_measurement_python`,
`copy_whole_colors_python` and `copy_camera_python` share the result path
with focus, region, annotation and figure copies. Match the action,
domain, endpoint and `request_id` before consuming the transient
`studio_action_result`. A success carries `python_code` as display text.
A refusal carries `error_message`. Discard replies to superseded requests
or removed rows. The Whole representation uses its existing summary field
`representation_python`. The flag `has_atom_colors` enables a separate
on-demand copy of the RGB layer.

Camera, figure and comparison requests use the same live capture barrier. The host
binds the request to its originating canvas and returns the result to
the requesting panel, including a detached panel. Neither the panel nor
the project reader executes the displayed text.

The originating panel sends `comparison_revision` with
`copy_comparison_python`, `query_revision` and the set tag with
`copy_interaction_filter_python`, and the plan `revision` with
`copy_movie_python`. Recheck these values on the Python owner. An
independent comparison requires the right pose for that reference and
revision in the same reply as the primary pose and structure index.
An observation of a frozen tab includes `source_maps` for its ordered atom
and structure runs. Older observations can lack these maps.

These three actions and `copy_figure_python` emit a literal `replay` record
with the molecular binding, source maps, chemical state index, units,
reported software versions and runtime bundle SHA-256. The destination
checks the input before mutation. Versions are evidence for the user.
Interaction state import checks the analysis signature. Movie v2 takes
the prepared baseline from the destination after checking its digest.
Navigation and environment come from the plan. Paths and per-load IDs
remain local to the destination. The fragment installs the timeline
without playing it or launching an export.

`list_interface_sets` and `compare_interfaces` use `studio_action_result`
in the `interactions` domain. Both requests bind the primary tag, system
revision, analysis name and revision, query revision and request ID.
An active notebook mount can also offer sets in its sibling views.
The host returns `interface_sets` with labels, structure counts and
opaque tokens bound to the source and its filter. On submission it
checks the token again and resolves the group map and two weight vectors
through the public Python operation. The reply carries `interface_files`
with UTF-8 text for `comparison.json` and `contacts.csv`. The requesting
panel derives the preview and downloads from that snapshot. A new
reference clears the old correspondence and reference weights. Browser
requests cannot choose a path on the Python host.

`set_figure_spec` carries `figure_background` for the actual recipe background;
`figure_variants` lists the available publication variants. PNG controls and
dimensions use the actual background and renderer drawing buffer.

For browser HTML download, Studio sends `export_html` with a frontend-generated
`request_id`. Python replies with transient `html_export_ready`, the same ID,
`filename` and self-contained `html`. The requesting controller consumes the
reply once. It is excluded from popup scene replay and bypasses structure
streaming. Remote sessions retain their existing download URL delivery; Python
`view.export.html(path)` retains file output. This reply is a browser effect,
not persisted scene state.

## Negotiating live scene capture

Both widget and exported/native-host bootstraps advertise
`visual_state_capture: [1, 2]` after their initial completed draw. Python selects
version 2 when offered; older version-1 renderers retain the strict stopped-frame
path. This internal wire version does not change the scene/session file versions.

Version 2 captures the owning canvas's completed camera, structure, playback
and frame-dependent geometry under a correlated deadline. It permits playback
while freezing a detached recipe; scene/system/analysis revision changes still
reject. It introduces no second playback clock or scientific coordinate copy.
The primary/canvas-popup/detached-Studio requester and result owner remain
authenticated separately. Hidden/unavailable/disposed endpoints must provide a
real new draw or refuse; an expired/cancelled request cannot revive a file write.

The primary notebook widget offers `structural_geometry_capture: [1]` for
Blender preparation. The version-2 request adds the expected atom count and
active structural planes in Å. The reply attests the same perspective
camera and paused structure, the drawing size and a self-contained GLB
within the mesh budget. Python checks the reply and passes the mesh to the
external Blender worker. The capability uses the widget comm.
When the widget also advertises `structural_annotation_capture: [1]`,
Movie can request its visible single-atom callouts by tag, index and text.
The completed draw returns their applied anchors and label positions in Å.
Python independently checks each anchor against the sampled structure.

Movie additionally negotiates `movie_environment_capture: [1]`. A version-2
`request_visual_state` may explicitly request `movie_environment_capture: 1`.
The same completed-draw reader returns that version and `movie_environment`,
containing `background: {color: RGB}` and `lighting: {ambient, diffuse}`.
RGB is a 24-bit integer and the dimensionless intensities are finite in [0, 1];
diffuse names the first directional light, matching the scene setter. Unsupported
versions/values fail without fabricated defaults. Other native lighting channels,
page backgrounds and transparent page compositing are outside this profile.
Ordinary version-1/2 capture replies keep their shape when this option is absent.
Movie baseline capture and live rebase review require it; accepted recipes retain
the original declared environment separately from observed replay values.

The durable Jupyter/background and native Qt guards observe actual host
visibility and independent file restoration without injecting capabilities.
Wayland's minimized-state query is not a reliable oracle: native receiving uses
actual exposure/document visibility and explicitly labels hide/show remapping.
These are source guards; other platforms, clean installed artifacts and human
observations retain separate acceptance. See #319's owning receiving record.
