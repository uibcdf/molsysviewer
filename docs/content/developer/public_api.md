# Public API and stability

This page defines what is public API in MolSysViewer.
It also defines which contracts must remain stable.

## Public Python API

You treat these as public:

- `molsysviewer.View`
- `molsysviewer.Viewer`
- `molsysviewer.new_view(...)`
- `molsysviewer.load_session(...)`
- `molsysviewer.load_session_async(...)`
- `molsysviewer.load_project(...)`
- `molsysviewer.tools.*`
- `molsysviewer.demo` (demo viewers used by docs and tests)
- `molsysviewer.config.*` (configuration and user presets)
- `molsysviewer.config.load_project_config`
- `molsysviewer.styles.Style`
- `molsysviewer.styles.BUILTIN_SCENE_STYLES`
- `molsysviewer.styles.BUILTIN_FOCUS_STYLES`
- `molsysviewer.config.set_structure_scale_budget` / `get_structure_scale_budget`
- `molsysviewer.tools.export_runtime_asset` / `molsysviewer.tools.embed_iframe` / `molsysviewer.tools.preview`

If you rename, remove, or change behavior here, you update docs and add tests.

### Migrating the view class

The class `View` replaces `MolSysView` at both Python import paths.
Use `molsysviewer.View` or `molsysviewer.viewer.View` for a scene.
Use `molsysviewer.Viewer` for a collection. The corresponding MolSysMT
form key is `molsysviewer.View`. Use the coordinated MolSysMT revision
for form detection, conversion and tools discovery.

Update direct imports, type checks, annotations and form strings in the
same change. The old class name has no compatibility alias. Keep
`msv.new_view(...)` for constructing a scene or loading an existing view.
The collection and project methods follow the growing pre-1.0 API policy.
See {ref}`User_Viewer_Collections` for the notebook workflow.

### Composing views in Python

`molsysviewer.Viewer` and `molsysviewer.viewer.Viewer` refer to the same
collection class. You can compose and manipulate collections before
starting a renderer.

```python
import molsysviewer as msv

view_A = msv.demo["dialanine"]
view_B = msv.demo["pentalanine"]
with msv.Viewer(view_A, view_B, title="Two systems") as viewer:
    viewer.activate_view(view_B)
    assert viewer.active_view is view_B
    assert viewer.views == (view_A, view_B)
view_A.close()
view_B.close()
```

Each view has an editable `title`, a stable runtime `id` and an owning
`viewer` while attached. The ordered `viewer.views` tuple is a snapshot.
Use `add_view()` to append a detached view. For a headless destination,
`source.move_view(view, destination)` preserves its active member.
For a displayed destination, await `source.move_view_async(view, destination)`.
This selects the transferred member after its first successful draw.
Await `destination.rejoin_view(view)` to return to the previous position.
If a pinned window cannot move, close it before retrying.
Removing the active view selects
the next member, the previous member or a fresh welcome view when no
members remain. Closing the collection detaches its
members. Close each view explicitly when you are done with its scene.

In Jupyter, put `viewer.show()` at the end of a cell to display the
collection. The first `view.show()` for an unowned view creates an implicit
collection, available as `view.viewer`. Call `view.show()` on an owned view
to request a pinned output. Use `force=True` to request an additional output.
With a live collection, `await viewer.activate_view_async(view)` completes
after the initiating canvas draws and presents the requested scene and frame.
After clearing the outputs, `viewer.show()` restores the same collection.
Creating or duplicating a tab from notebook controls also waits for the
first draw before adding the new member. A confirmed **Close tab** has
the effect of `viewer.remove_view(view)`. It closes that collection's
pinned companion windows and leaves independent notebook outputs alive.

### Saving collections

`viewer.save_project(path)` uses Python state. Await
`viewer.save_project_async(path)` to capture visible renderers and retain
Python state for hidden members. The timeout limits capture. Both writers
check the project again before replacing the destination. Use
`msv.load_project(path)` to open a new collection with new runtime IDs.
`viewer.project_dirty` compares Python state with the last project save
or load, including named interaction analyses without a display and the
Movie recipe. A stale Movie binding prevents saving but still permits
checking for edits. A single-view save leaves this comparison in place.

`viewer.project_changes` returns a detached dictionary. Its `collection`
tuple reports `unsaved`, `title`, `active_view`, `membership` and `order`.
Each record in its `views` tuple contains the runtime `id`, the `title`
and a `changes` tuple. Categories include `unsaved`, `added`, `removed`,
`title`, `system`, `camera`, `frame`, `scene`, `analyses`, `movie` and
`providers`. A removed member retains its saved title in the report.
Only managed edits advance the molecular revision. The summary includes
the last Python camera observation. Use live capture when the latest draw matters.

Notebook and Qt close controls check the current project again at the
time of the decision. A save captures the whole collection before removal.
A notebook decision belongs to its initiating display and canvas. The
dialog accepts a new MSVP basename in the kernel's working directory. Qt
uses a local file chooser. Both publish with an atomic hard link from a
temporary file in the destination directory. A filesystem that cannot
create the link leaves the project open. An existing file is never
replaced by a close dialog. Explicit Python close and removal methods do
not prompt. Clearing an output only retires that display.

An add-on can declare `AddonSpec.project_codec` with a positive integer
`version`, `dump(view)` and `restore(view, data)`. Return a JSON object
or `None` from `dump`. Validate the payload in `restore` before mutating
the view. Keep the codec independent of live widgets and running jobs.
Recovery checks the collection layout and every provider envelope before
calling the first project `restore` hook. The host checks whether each
provider is enabled and matches the schema version and molecular input.
The provider owns validation of the data inside its envelope.
Unavailable payloads are retained on resave and reported through
`viewer.project_warnings`. See {ref}`User_Export_Project`.

### Uniform argument validation

The addon extension API remains available as `molsysviewer.addons` and
`view.addons`; MolSysMT itself is the native backend.

Every ordinary supported public function uses ArgDigest and declares
`skip_digestion=False`, including scene-handle methods and delegated queries.
Use `skip_digestion=True` only for inputs already normalized; lifecycle checks
still apply. Constructors, properties and Python protocol methods are outside
this callable inventory. Public wrappers expose named arguments.

Create an annotation with `view.annotations.add(...)`. `add_annotation` has
been removed before 1.0. Queries such as `records()` and `info()` return detached
nested data. After undo, import or deletion, reacquire handles through their
manager: an old handle cannot mutate a replacement object with the same tag.
Region and layer registries support dictionary reads; mutate through manager
methods. Rejected operations and no-ops preserve redo.

Scene identity fields (`tag`, `kind`, `layer_tag`, and region `uid`) are
read-only. Use `set_tag()` and the owning membership operation to change them;
`Region.rename()` remains available. Layer attachment, region boolean
operations and camera focus reject handles from other views or retired handles,
including when digestion is bypassed.

Shapes, annotations, measurements and visual interaction sets expose detached
`info()` records. An annotation also exposes `set_text()`, `set_style()`,
`set_anchor()` and `focus()`. Object focus uses physical `duration` and
`extra_radius` quantities; `duration_ms` remains a compatibility argument.
Interaction sets focus supported geometry in the visible structure and raise
when it has no positions. Their scientific contracts remain experimental.

For shapes, the experimental read-only `shape.reference` gives the logical
identity across scene Undo and Redo. `view.shapes.resolve(reference)` returns
the current handle or `None` if the original shape is absent. See
[tracking figures through scene history](addons.md#tracking-shapes-through-scene-history).
The experimental `view.shapes.derived_from(structure_indices)` context binds
new shapes to molecular inputs for automatic retirement on accepted edits.
See [drawing results derived from molecular coordinates](addons.md#drawing-results-derived-from-molecular-coordinates).
The experimental `view.on_molecular_change(callback)` and
`view.off_molecular_change(callback)` let add-ons track accepted changes to
their scientific inputs on one live view.
The experimental `view.addons.manager.post_to_owner(callback)` queues an
add-on worker completion on the owning host loop. See
[delivering worker completions](addons.md#delivering-worker-completions).

Region molecular queries and layer membership queries reject retired handles.
The default `Region.get(element="system", ...)` scopes atom-dependent results
to the region; box and time keep the provider's global structural meaning.
Use `region.set_mode("dynamic")` or `region.mode = "dynamic"` to change an
eligible recipe's evaluation mode with undo/redo.

Annotation and measurement managers return `Annotation` and `Measurement`
handles, respectively. `Layer` groups these and other scene members.
InteractionSet `filter` and `style` return detached copies. Edit the live set
through `set_filter()`, `set_color()`, `set_alpha()` and `set_radius()`.

### Reviewed public call-shape contract

The separate `devtools/public_api_contract.py` guard records public callables,
constructors and owned properties, including ordered parameters, parameter
kinds, typed defaults, async calls and getter/setter availability. It reuses the
real roots of the digestion inventory and closes its temporary Views.
Inherited builtin constructors are named explicitly when Python exposes no
inspectable signature; the guard does not invent one.

`devtools/public_api_stability.json` records the reviewed classification rules
for this pre-1.0 snapshot: established public factories/tools/configuration,
the explicitly growing object API, and experimental scientific/session/native/
remote boundaries. A snapshot does not publish 1.0 or promote experimental
scientific contracts. All declaration drift requires review, including compatible
additions; the report distinguishes additions/extensions from breaking call
changes and classification review. A classification edit cannot conceal a
breaking signature change.

Run `python devtools/public_api_contract.py` to check drift. After reviewing an
intentional change, `--write-baseline` records it in
`devtools/public_api_contract_baseline.json`; regeneration itself is not approval.
`tests/test_public_api_contract.py` also receives the real current surface and
independent Python binding controls. ArgDigest coverage remains its separate
gate. Annotation spelling and private implementation names are excluded;
scientific behavior, units, return semantics and persistence retain their
own behavioral tests. Reconcile adopted figure/Movie additions before a future
candidate freeze.

`view.trajectory_plot.show(..., observations=[...])` and its `update` alias
retain optional detached producer JSON, one object or `None` per series.
Historical observation rows survive extraction and persistence. Unknown schemas
remain literal data, outside core scientific interpretation or current-source
authentication. See the [figure observation contract](https://github.com/uibcdf/molsysviewer/blob/main/devguide/figure_observation_contract.md)
for limits, producer ownership and exact-input preservation. This additive
source field does not promote a producer's experimental scientific schema.

### Editing a structure comparison

`view.set_structure_comparison(molsys, ...)` freezes one independent
structure for the right pane. The additive, growing method
`view.update_structure_comparison(*, reference_atom_pairs=None, representation=None, sync_cameras=None)`
edits this snapshot or one created from a second tab. Each `None` preserves
the current setting. A list replaces the entire correspondence and `[]`
clears it. Invalid pairs leave both panes unchanged. The source tab can
already be closed. Existing callers and saved states need no migration.

The primary representation belongs to `view.whole`. Reference styles are
`cartoon`, `ball-and-stick`, `line` and `spacefill`. Camera synchronization
leaves the coordinates untouched. The scientific provider owns any fit and
the caller supplies the correspondence on the two loaded atom axes.
See [the TcTIM example](../user/viewer/studio.md#comparing-two-independent-systems).

### `config.set_structure_scale_budget(budget_bytes)`

MolSysViewer materializes **every** selected structure: `view.molsys` is the
complete selected system, and scientific operations, add-ons and measurements
rely on that. A large trajectory is therefore held in full, in Python and in the
browser.

To keep that honest, a load whose coordinates exceed a budget warns with the
measured size and a concrete `structure_indices` subset that fits. The default
ceiling is 256 MB of coordinates (`atoms x structures x 3 x float32`).

```python
import molsysviewer as msv

msv.config.set_structure_scale_budget(1024 * 1024 * 1024)  # allow up to 1 GB
msv.config.set_structure_scale_budget(0)                   # silence the warning
msv.config.get_structure_scale_budget()                   # current ceiling
```

It **warns, never refuses** — only you know what your machine can hold. Note
that opening a canvas popup roughly doubles the renderer-side cost, because two
Mol* instances each keep their own coordinate axes.

Current scope clarification for `Style`:

- the current public slice is scene-recipe oriented
- it is still backed by the existing whole-representation pathway
- it does not yet include an independent scene-look layer such as
  `default-look` or `illustrative`

`new_view(...)` includes a convenience argument `load_mode`:

- `"selection"` (default): `selection` subsets the loaded system.
- `"all"`: the full system loads, the whole baseline is hidden, and a
  region tagged `"selection"` is created for the selection.

`View(background=...)` and `new_view(..., background=...)` set the
initial canvas background. Pass `"dark"`, `"light"` or a custom color such
as `"#1a1a2e"`. Omit the argument or pass `None` to use the default scene
background. If you pass an existing `view` to `new_view()`, `None` preserves
that view's background and an explicit color or preset applies after a
successful load. Change the background later with
`view.scene.set_background(...)`.

`new_view(..., chemical_state=index)` and `view.load(..., chemical_state=index)`
project a single existing MolSysMT state across the view's structures.
`view.chemical_state_index` reports the resolved index or `None` when the
system has no resolved state. The reference policy remains the default. The
explicit index is available for a single source in an empty view or for a
replacement. Copy, extract and scene rebuilds of the same MolSys preserve the
projection. Replacing the system without an index uses the reference policy.
Composition of independently projected chemical states requires a separate
correspondence contract. See {ref}`User_Export_Displayed_Chemical_State`.

`molsysviewer.tools.basic` is now a public module. Current public helpers there include:

- `extract(...)`
- `copy(...)`
- `concatenate_structures(...)`
- `merge(...)`

Removed before 1.0:

- `molsysviewer.tools.basic.{get, select, info, convert, contains, compare,
  is_composed_of}`
- `molsysviewer.tools.basic.{remove, add, set, append_structures}`
- top-level `molsysviewer.tools.*` reexports for those removed functions
- `view.{remove, add, set, append_structures}`
- `view.whole.{remove, add, set, append_structures}`

Removed in 0.22 (`uibcdf/molsysviewer#71`, executed in `#75`):

- `view.{get, select, convert}` — ask the whole or a region: `view.whole.get(...)`,
  `region.get(...)`. They are thin wrappers over MolSysMT, so `msm.get(view, ...)` works too
- `view.contains` and `view.is_composed_of`, and their `whole` and `region` counterparts —
  `get` carries the same information (`whole.get(n_waters=True) > 0`, and the set of
  `molecule_type`), and `msm.contains(view, ...)` still answers directly
- `view.{hide, isolate}`, the `selection` half of `view.show()`, `view.atom_mask` and
  `view.visible_atom_indices` — the cross-cutting atom mask never reached `export_state`,
  so anything hidden through it came back on reload. Visibility belongs to the whole and to
  regions, which a saved scene does carry
- `ViewerInfo` and `RegionInfo`, with the two-section output they held: each `info` now
  answers about one subject
- `apply_system_edit(..., visible_atom_indices=...)`

Added in the same change: `whole.convert(...)` and `region.convert(...)`.

Pure molecular-system reads should use `view.whole.*`, `region.*`, or `molsysmt.*(view, ...)`.
Advanced molecular adoption/reconciliation uses `view.apply_system_edit(...)`;
existing coordinate/cell setters retain their documented contracts. General
preparation and editing belong to the scientific tools and their add-on
integration. The redesigned experimental MolSysMT source addon provides bound
queries, extraction, managed removal and coordinates/box setting through `view.addons.molsysmt` when
installed with a compatible host; published-package qualification is separate.
Calculate interactions through explicit family methods,
such as `view.interactions.hbonds.get_buch_hbonds(...)`. MolSysMT is the
scientific backend; automatic metadata discovery supplies its addon namespace,
without a hardcoded built-in registration. See {doc}`addons` for current limits.

The user-facing translation table is in
{doc}`../user/introduction/migrating_to_0_22`.

`View` is also explicitly growing an inspection-oriented object API beyond the minimal viewer shell. Public user-facing methods now include:

- `close()`
  - `closed` reports that the view is retired, including when cleanup raises
  - attempts independent owned cleanup despite provider or transport failures
  - preserves a single error or groups multiple errors; repeat `close()` to retry failed actions
  - successful cleanup is idempotent; a failing external resource remains pending until its cause is corrected
  - views can also be used as context managers to close them on block exit
- `attributed_to(owner)`
  - context manager for add-ons creating scene objects through the public API
  - objects created inside expose the immutable informational property `owner`
  - attribution does not grant ownership rights or prevent user operations
- `load(..., mode="add" | "replace" | "append_structures" | "auto", ...)`
  - current default is `mode="add"`
  - first load initializes `whole` without creating an automatic region
  - second additive load back-fills block 1 and creates block 2 as automatic regions
  - later additive loads create only the new automatic load-region
  - `mode="append_structures"` is explicit structural extension:
    - it does not add atoms
    - it does not create automatic load-regions
    - it may attach the first structures to a topology-only `_molsys`
  - `mode="auto"` is currently a conservative first version:
    - empty viewer -> `replace`
    - same atom count + no topology in the input -> `append_structures`
    - same atom count + matching topology -> `append_structures`
    - different atom count -> `add`
- `apply_system_edit(new_molsys, atom_index_map=None, structure_index_map=None, ...)`
  - advanced integration primitive for add-ons and tooling
  - replaces the view's molecular system and reconciles viewer-owned state
    (regions, selections, visibility, colors, shapes, annotations,
    measurements, layers, and index mappings)
  - `structure_index_map[j]` declares the old structure at new position `j`,
    including reordered/repeated positions. None explicitly declares a new
    structure without an old scene origin. Per-structure shapes and trajectory
    cards must be cleared before adding such positions; absent values are never
    invented. Filters, player and known source maps follow declared origins
  - attached analyses must already match the adopted system; default coverage
    invalidation remains conservative, and explicit preservation is a caller
    declaration rather than a new calculation
  - does not define molecular edit semantics; those belong to MolSysMT or an
    add-on
- `view.whole.convert(...)` and `view.regions[name].convert(...)`
  - convert the whole system or a saved region to a molecular form without
    changing the scene
- `addons.manager.system_edits`
  - generic provider integration service: `read(callback)`,
    `execute(callback, name=..., update_view=True, rejection_check=None, axis_growth=None)`, `get_status()`,
    `synchronize()` and explicit recovery `replace(molecular_system)`
  - replacement can opt into atomic review conditions with keyword-only
    `expected_target` and `expected_revision`; a supplied nonnegative revision
    checks exact primary identity (including an expected empty target) and the
    view's managed revision before loading. Stale/uncertain reviews reject
    without changing state. Ordinary replacement retains its explicit recovery
    semantics; unobserved external/raw writes still need reconciliation
  - provider adapters own scientific execution and correspondence declarations;
    the host composes retained maps, guards old-index scene actions and retries
    scene synchronization without repeating science
  - unresolved managed edits block ordinary scene actions and load; raw external
    MolSysMT calls/array edits are not observed automatically
- `extract(...)` — returns a new **view** of a structural subset, with the scene migrated
- `addons.manager.presentations` — experimental source integration for independent
  result Views: `prepare(initializer, title=...)`, `get(presentation_id)`,
  `records()`, idempotent `close(presentation_id)` and host `destinations`.
  Preparation returns a handle without displaying; `get` returns its View.
  [The addon author contract](addons.md) defines explicit notebook/window
  presentation and lifetime. Native addon extraction/copy still return molecular
  data, and scientific wrappers never display implicitly.
- `addons.manager.result_plots` — experimental live floating cards for add-on
  results. `show(addon, points, callback, ...)` returns a card ID and `close(card_id)`
  retires it. Point activation supplies the original result key to Python. See
  [floating plots for independent results](addons.md#floating-plots-for-independent-results).
- `addons.manager.point_placement` — experimental live placement of a point
  on an explicit molecular plane. `arm(addon, plane_point, normal, callback, ...)`
  returns a draft ID. `cancel(placement_id)` retires it. See
  [placing a point on a work plane](addons.md#placing-a-point-on-a-work-plane).
- `info(output_type="styler" | "dataframe" | "dictionary")`
  - **the scene**: one row per scene object across whole, loads, styles, regions,
    annotations, layers and the active selection. It says nothing about the molecular
    system — that is `view.whole.info(...)`, and for a subset, `region.info(...)`
  - `contains` and `is_composed_of` were removed: `get` carries the same information
    (`whole.get(n_waters=True) > 0`, and the set of `molecule_type`), and `msm.contains`
    and `msm.is_composed_of` still accept a view
- `focus_selection(...)`
- `focus_region(...)`
- `make_regions_by(...)`
  - limited for now to `element="chain" | "molecule" | "entity"`
- `get_last_hover_event()`
  - hover transport is off by default; reports `kind="telemetry_disabled"`
    while off and `kind="telemetry_waiting"` before the first enabled sample
- `hover_telemetry_enabled` (boolean property)
  - explicitly enables or disables browser-to-Python hover telemetry
  - registered `on_hover` callbacks keep telemetry enabled until the last one
    is removed
- `get_last_click_event()`
  - current interaction payloads are intentionally minimal and atom-centric
- `hover_target`
  - `info()`
  - `is_empty()`
  - `is_empty()` raises while telemetry is disabled or waiting for its first
    sample; those states are not equivalent to an empty canvas target
- `context_target`
  - `info()`
  - `is_empty()`
- `get_last_active_selection_event()`
- `styles`
  - `add(tag, style, ...)`
  - `apply(...)`
  - `builtin_tags()`
  - `builtin_records()`
  - `representation_types()`
  - `representation_type_records()`
  - `representation_param_schema(representation)`
  - `representation_param_schema_records()`
  - `representation_presets()`
  - `representation_preset_records()`
  - `contains(tag)`
  - `get(tag)`
  - `get_builtin(tag)`
  - `tags()`
  - `records()`
  - `count()`
  - `clear(tag=None)`
  - `current()`
  - `info()`
  - `structural_color_schemes()`
  - `structural_color_scheme_records()`
  - `structural_size_schemes()`
  - `structural_size_scheme_records()`
  - `molstar_color_themes()`
  - `molstar_color_theme_records()`
  - `molstar_size_themes()`
  - `molstar_size_theme_records()`
  - `load_project_config(path, apply_default=False)`
  - `focus(style_or_tag=None, *, selection, atom_indices, representation, **params)` — additive overlay over the current scene
  - `clear_focus(tag=None)` — remove one or all active focus overlays
  - `focus_tags()` — list of currently active focus overlay tags
  - `builtin_focus_tags()` — list of built-in focus style names
  - `builtin_focus_records()` — list of built-in focus style info dicts
  - `get_builtin_focus(tag)` — retrieve a built-in focus `Style` by name
- `load_project_config(path, *, apply_default=False)` — convenience bridge: applies styles and add-on defaults from a `_molsysviewer.py` config file in one call
- `active_selection`
  - `info()`
  - `is_empty()`
  - `clear()`
  - `focus(...)`
  - `new_region(...)`
  - `add_label(...)` — deprecated alias for `annotations.add_label_from_active_selection(...)`
  - `save(...)`
  - clearing a selection does not remove molecular atoms; the retired MolSysMT
    addon removal action is rejected without changing the selection or system
- `view.selections`
  - `add(tag, *, atom_indices, items=None)` — direct-index shortcut, no MolSysMT lookup
  - `add_selection(tag, selection, *, element, mask, syntax)` — MolSysMT-based selection
  - `add_from_active_selection(tag)`
  - `activate(tag)`
  - `view.selections.tags()` (method)
  - `count()`
  - `contains(tag)`
  - `get(tag)`
  - `records()`
  - `info(tag=None)`
  - `set_tag(tag, new_tag)`
  - `delete(tag)`
  - `clear(tag=None)`
- `get_last_measurement_created_event()`
- `new_region_from_active_selection(...)`
- `show_orientation_axes(selection="all", *, atom_indices=None, tag=None, alpha=None)` — overlay Mol* orientation-ellipsoid axes; returns Region
- `show_best_fit_plane(selection="all", *, atom_indices=None, tag=None, alpha=None)` — overlay Mol* best-fit plane; returns Region
- `view.annotations.add_label_from_active_selection(...)`
- `view.measurements.count()`
- `view.measurements.records()`
- `view.measurements.info()`
  - current first slice: interactive `distance` / `angle` / `dihedral` measurements are registered automatically as replayable viewer state
  - `info()` and `records()` now expose endpoint metadata:
    - `endpoint_kinds`
    - `endpoint_policy`
    - `endpoint_labels`

Shape methods that accept per-structure arrays are also public:

- `view.shapes.add_sphere(..., structure_centers=[array_per_structure, ...])`
- `view.shapes.add_triangle_faces(..., structure_vertices=[array_per_structure, ...])`
- `view.shapes.add_links(..., structure_coordinate_pairs=[array_per_structure, ...])`
- `view.shapes.add_channel_tube(..., structure_centers=[array_per_structure, ...])`
- `view.shapes.links.add_hbonds(structures=[None | [[donor, acceptor], ...], ...])`
  - per-structure atom-index pairs; JS resolves coordinates from the current loaded structure
  - `None` in a slot hides the shape for that structure
  - arrays are in Angstroms (raw); `add_hbonds` uses atom indices (topology-only)

Related object wrappers are also part of the intended public surface:

- `view.whole.focus(...)`
- `view.whole.set_color(color)`
- `view.whole.set_color_by_property(values, *, name, source, element, indices, ...)`
- `view.regions[tag].set_color_by_property(values, *, name, source, element, indices, ...)`
  - Both experimental methods replace one owner's colour layer. Inspect its
    read-only `color_property` for detached magnitudes, mask, source, original
    and current indices, atom membership, unit, range and resolved palette.
    [Mapped properties](../user/scene_management/whole.md#map-a-scalar-property)
    require PyUnitWizard with `QuantityRecord` support. The RGB layer remains
    usable by existing renderers. Readers predating this feature may discard
    the scalar data when they save the scene again.
- `view.regions[tag].focus(...)`
- `view.regions[tag].set_color(color)`
- `view.regions[tag].show_only(...)`
- `view.regions[tag].enable(...)` / `.disable(...)` and read-only `.enabled`
  - suspend/reapply visual effects while preserving selection, style and the
    hidden request; `show()` / `hide()` do not enable a suspended region
  - enabled Hide masks its atoms on Whole and hides its own representations;
    other region representations remain independent
- `view.regions[tag].rename(new_tag)`
  - renames the region in Python state and sends `rename_region` to JS
  - `_build_export_messages()` rewrites prior region ops to use the new tag, so the export replay uses the final name directly
- `view.selections[tag].info()`
- `view.selections[tag].activate()`
- `view.selections[tag].focus(...)`
- `view.selections[tag].new_region(...)`
- `view.selections[tag].add_label(...)`
- `view.selections[tag].set_tag(...)`
- `view.selections[tag].delete()`
- `view.annotations.add(text, selection=..., atom_indices=..., position=..., syntax=..., tag=..., layer_tag=..., label_style=...)`
  - primary entry point for persistent labels anchored to atom selections
  - anchor resolves via MolSysMT selection string or explicit `atom_indices`
  - `syntax` is honored; `kind` currently accepts only `"label"`
  - an absolute physical `position` is an alternative anchor
  - `label_style` accepts a dict with optional keys: `color` (CSS hex string), `size_em` (float), `background` (bool), `background_opacity` (float 0–1)
  - `add_label(group_index=...)` is a deprecated alias; use `add` instead
- `view.annotations.add_label_from_active_selection(text, tag=..., label_style=...)`
  - anchors to all atom indices in the last active canvas selection (multi-group supported)
  - `label_style` accepts the same dict as `add` (`color`, `size_em`)
- `view.annotations.set_anchor(tag, selection=..., atom_indices=..., position=..., syntax=...)`
  - reanchor an existing label to a different atom set
  - `set_group_index(tag, group_index)` is a deprecated alias; use `set_anchor` instead
- `view.annotations.set_text(tag, text)`
- `view.annotations.set_tag(tag, new_tag)`
- `view.annotations.set_layer_tag(tag, new_layer_tag)`
- `view.annotations.tags()` (method)
- `view.annotations.count()`
- `view.annotations.contains(tag)`
- `view.annotations.get(tag)`
- `view.annotations.records()`
- `view.annotations.info(tag=None)`
- `view.annotations.show(tag)`
- `view.annotations.hide(tag)`
- `view.annotations.delete(tag)`
- `view.annotations.clear(tag=None)`
- `view.measurements.add_distance(atom_indices, tag=..., layer_tag=..., measurement_style=...)`
- `view.measurements.add_angle(atom_indices, tag=..., layer_tag=..., measurement_style=...)`
- `view.measurements.add_dihedral(atom_indices, tag=..., layer_tag=..., measurement_style=...)`
  - `measurement_style` accepts a dict with optional keys: `color` (CSS hex), `size_em` (float), `background` (bool), `background_opacity` (float 0–1)
- `view.measurements.tags()` (method)
- `view.measurements.contains(tag)`
- `view.measurements.get(tag)`
- `view.measurements.show(tag)`
- `view.measurements.hide(tag)`
- `view.measurements.delete(tag)`
- `view.measurements.clear(tag=None)`
- `view.measurements.set_tag(tag, new_tag)`
- `view.measurements.set_layer_tag(tag, new_layer_tag)`
- `view.selections.add_from_active_selection(...)`

Scene-object managers use the same callable discovery vocabulary. In
particular, `view.shapes.tags()` (method) and `view.layers.tags()` (method)
provide their live tags, and new logical layers are created with
`view.layers.add(tag, ...)`.

Tags are unique within a scene domain, not across the entire scene. A shape,
annotation, measurement, region, selection, and layer may deliberately share
the same tag; APIs resolve identity as `(domain, tag)`.
- `view.movie`
  - `add_keyframe(time_ms, *, camera, structure_index, layer_visibility, easing)`
  - `add_visibility_transition(tag, visible, at_time_ms)`
  - `add_camera_orbit(duration_ms, *, n_turns, n_keyframes, easing)`
  - `add_structure_sweep(*, from_index, to_index, duration_ms, start_time_ms, end_time_ms)`
  - `play(loop=False, start_time_ms=0.0)`
  - `stop()`
  - `clear()`
  - `duration_ms` (property)
  - `keyframes` (property)
  - `info()`
  - `to_dict()` / `from_dict(data)`
  - `save(path)` / `load(path)`
  - `export(path, *, fps, width_px, height_px, format, timeout_s)` is the
    blocking version-1 video route. It collects rendered frames and encodes
    them with ImageIO and its FFmpeg support.
  - Experimental version-2 recipes use `set_baseline(duration_ms, *, camera, state=None)`,
    `set_duration(duration_ms)`, `add_track(track)`, `update_track(tag, *, keys)`,
    `remove_track(tag)`, `validate()`, `evaluate(time_ms)`,
    `await seek_async(time_ms, *, timeout=5.0)`,
    `await play_async(loop=False, start_time_ms=0.0, *, timeout=5.0)` and
    `await pause_async()`. Evaluation, preview and session persistence are
    described in [Timeline and keyframes](../user/movie/timeline.md#independent-tracks-experimental).
    `await capture_baseline_async(duration_ms, *, timeout=5.0)` starts an empty
    track recipe from an acknowledged primary-canvas camera/structure and
    supported resolved background/lighting, retaining the original declared
    intent separately. This requires `movie_environment_capture: [1]`.
    `await reset_async(*, timeout=5.0)` restores the recorded scene before
    time-zero keys and returns its acknowledged state. These are experimental;
    [capture/reset semantics](../user/movie/timeline.md#capturing-and-restoring-the-baseline)
    distinguish recipe replacement, object Undo, cancellation and state-import
    scope from scientific editing and unrecorded renderer settings.
    `review_rebase(*, camera=None)` returns a detached change/conflict/candidate
    report; `rebase(review)` accepts only a current unedited review, preserving
    every key and leaving the live scene unchanged. These experimental headless
    operations use the current Python scene/frame and keep the old baseline
    camera unless explicitly replaced. The [rebase reference](../user/movie/timeline.md#reviewing-changes-to-the-baseline)
    specifies static-definition checks, excluded editor/projection fields,
    derived layer flags and logical layer/member visibility composition.
    `await review_rebase_async(*, timeout=5.0)` instead observes a coherent live
    camera/frame/environment without changing the recipe or scene. Explicit
    `rebase(review)` accepts the latest unchanged per-view observation ticket;
    tickets are ephemeral while accepted baseline metadata persists normally.
    The [appearance catalogue](../user/movie/timeline.md#animating-appearance)
    adds uniform colours/alpha, simple representations, text and declared
    background/lighting without new authoring method signatures.
  - `view.movie.export_async()` (method) is experimental and asynchronous.
    It samples version-2 tracks through the live primary renderer and streams
    MP4/H.264, WebM/VP9 or AV1, and PNG/manifest ZIP output. The HTML route
    creates an offline interactive presentation and can run headlessly.
    The keyword-only `codec="auto"` prefers VP9 then AV1 for WebM. An explicit
    codec choice requires that encoder. The manifest records the selected policy
    and executable identity.
    Media output requires ImageIO and video additionally requires imageio-ffmpeg.
    The [export reference](../user/movie/export.md)
    documents resolution, rational rate, quality, composition, finite waits,
    progress, cancellation and atomic destination behavior.
  - `view.movie.configure_prepared_cycles()` (method),
    `view.movie.open_prepared_cycles_preview()` (method) and
    `view.movie.export_prepared_cycles_async()` (method) serve the experimental
    prepared 181L/HED Movie at 2 or 24 fps. The prepared Movie binds the
    session, scene samples, overlays and renderer identity before export.
    See {ref}`User_Movie_Prepared_Cycles`.
- `view.on_hover(callback)` / `view.off_hover(callback)`
- `view.on_click(callback)` / `view.off_click(callback)`
- `view.on_context(callback)` / `view.off_context(callback)`
  - reactive (non-polling) Python callbacks for interaction events
  - callbacks receive the same payload dict as `get_last_hover_event()` etc.
  - multiple callbacks per event type are supported; `off_*` removes a specific one
  - the first hover callback enables hover telemetry without reloading; removing
    the last disables it unless `hover_telemetry_enabled` was explicitly set
- `view.on_frame_change(callback)` / `view.off_frame_change(callback)`
  - callbacks receive independent dictionaries containing `event="frame_changed"`,
    `frame` and `is_playing`; `frame` uses the current loaded MolSys index space,
    also used by `view.player.index`, not the input's pre-extraction index space
  - successful Python player navigation/playback notifies synchronously after state and
    visible-box updates; canvas navigation uses the same owner, while playback
    feedback notifies when received by Python
  - these events describe accepted Python authority state, not completed GPU
    rendering; repeated seeks or identical frame/playback echoes do not duplicate
    events, and playback-state changes notify at the same frame
  - callback dictionaries are detached, callback failures do not stop delivery,
    reentrant navigation retains event order, and closing releases subscriptions
  - invalid frame indices, provider/transport failures and closed views do not
    publish successful navigation; callback management retains the existing
    managed-edit guard, while close always releases registered subscribers
- `view.export_state()` → JSON-serializable dict
  - captures the scene objects, clipping sections and Whole, together with
    recorded background, lighting, figure and box-display settings
- `view.import_state(state, *, clear_first=True)`
  - replays a state dict onto a viewer with compatible structure
  - `clear_first=True` wipes existing scene objects, clipping sections, selections, and regions before replay
- `view.save_state(path)` / `view.load_state(path, *, clear_first=True, on_conflict="raise")`
  - atomic UTF-8 JSON file convenience around `export_state()` / `import_state()`
  - stores the scene **and the vantage point**: camera, current structure index and
    playback settings travel under a `view` key. Synchronous `save_state` requests a
    best-effort camera refresh; a busy notebook may retain its cached snapshot.
    `export_state` reads the cached snapshot, which can also be set from Python
  - a state file excludes the molecular system and Undo/Redo history
  - load the same or a compatible structure before calling `load_state()`; onto a
    different structure, region recipes are re-resolved and everything else is matched by
    atom identity, with whatever fails marked broken
- `view.save_session(path)` / `molsysviewer.load_session(path, *, view=None, **kwargs)`
  - an **experimental** `.msv` zip carrying `manifest.json`, `state.json` and
    `structure.h5msm`. A configured version-2 Movie recipe adds `movie.json`.
  - reference-state views use manifest version 1. Explicit chemical-state
    projections use version 2. The reader supports both versions. A compatible
    MolSysMT backend preserves named interaction analyses in the stored system.
  - `load_session` returns the view containing the saved system and scene.
    Pass `view` to replace an existing view. Factory options in `kwargs`
    configure a newly created view. The stored trajectory determines the file size.
- `await molsysviewer.load_session_async(path, *, view=None, on_progress=None)`
  - experimental, additive API for the same MSV contents. Call it on the
    destination's event loop. It returns a fresh or supplied `View`.
  - The optional synchronous callback receives detached dictionaries with
    a `stage` key. The stages are `queued`, `reading_manifest`,
    `extracting_system`, `reading_system`, `checking_session`, `reading_sources`,
    `checking_identity` and `checking_scene`. A callback exception aborts preparation.
  - Task cancellation, supersession, a conflicting edit or closure raises
    `asyncio.CancelledError`. Native work can finish after cancellation,
    with its result discarded. Final scene validation and installation run
    synchronously on the owner. Drawing follows on each connected surface.
- `await view.save_state_async(path, *, timeout=5.0)` /
  `await view.save_session_async(path, *, timeout=5.0)`
  - explicit live capture from the primary canvas, followed by the same atomic writers
  - camera and frame are acknowledged after preceding scene work and a completed draw;
    another camera push cannot replace the captured payload
  - the current runtime negotiates coherent moving-frame capture; older v1 renderers
    retain stopped-frame validation. Camera/structure/playback and frame-dependent
    geometry describe one completed draw without pausing the live view
  - a changed molecular/scene/analysis revision, missing renderer, capture timeout or cancellation before
    writing preserves the destination; there is no silent cached-camera fallback
  - timeout is in seconds for capture only; serialization then runs on the owning thread
  - #319 receives source Jupyter/Qt, Studio, addressed popups and hidden-host
    refusal/recovery. Those recorded host scopes do not qualify clean installed
    packages, other platforms or human acceptance
- `view.camera.get_snapshot(*, pretty=False)` / `view.camera.set_snapshot(snapshot, *, duration="0 ms")`
  - a detached dict from the camera cache. The frontend updates it, and
    `set_snapshot()` can populate it before rendering. An empty cache returns
    `None`. `pretty=True` formats a stored snapshot as JSON.
  - `view.get_camera_snapshot()` and `view.set_camera_snapshot(...)` remain
    compatibility wrappers over this manager; a snapshot read uses the cached camera
- `view.zoom(selection="all", ..., *, duration="250 ms", extra_radius="4.0 angstroms", min_radius="1.0 angstroms")`
  - frames a selection. The three durations and radii are quantities, not bare numbers —
    `duration_ms` remains as a deprecated alias
- `view.whole.set_representation(representation=None, *, preset=None, **params)`
  - the whole's own representation, distinct from any region's
- `view.player.` — `play()`, `pause()`, `go_to_first()`, `go_to_last()`,
  `go_to_structure(i)`, and the `index`, `fps`, `mode`, `direction`, `is_playing`,
  `n_structures` properties
- `view.trajectory_plot.` — `show()`, `hide()`, `update()`, `clear()`
- `view.build_popup_scene_snapshot(mode, endpoint=None, include_molecular=True)`
  - the message list a popup surface replays to reach the current scene
- `molsysviewer.config.set_default_standard_units(standards)`
  - the unit standards new quantities are expressed in
- `view.set_structure(index)`
- `view.play(fps=..., step=...)`
- `view.pause()`
- `view.set_play_speed(fps)`
- `view.current_structure_id` (property)
  - structure/trajectory navigation controls; `@signal(tags=["structures"])`

### Notebook rendering

`View` implements the Jupyter display hook (`_repr_mimebundle_`). This means:

- If a `View` instance is the last expression in a notebook cell, it renders automatically.
- `View.load(...)` does **not** return the viewer, so it does not trigger rendering on its own.
- Put `view.show()` at the end of a notebook cell to present a View. A forced
  call can display the same View again. Clearing its last output lets a later
  call present it again.
- Building, styling, extracting and saving a View can run before its first
  notebook display. Reading `view.widget` explicitly creates or retrieves its
  host channel. Use `view.set_dimensions()` to configure the canvas's width
  and height before display.

## Managing scientific interactions (experimental)

`view.interactions` is a native scientific manager. It uses MolSysMT internally
and requires its experimental public `Interactions` and H5MSM APIs; no addon
registration is needed. The dependency floor is `molsysmt>=0.23.0`. Its result,
page and detector APIs remain experimental even when the provider package reaches
1.0; qualification of one exact pair does not guarantee future compatibility.
Scientific analyses and visual sets are separate: attaching
or computing stores an analysis; `add()` creates its filtered graphical set.
The native Interactions Studio tab offers Calculate, Stored analysis and H5MSM
file routes using the same public methods.
Feature availability is checked before scientific interaction operations; an unavailable
backend produces an explicit compatibility error and disables Studio creation.

```python
import molsysviewer as msv

view = msv.demo["pentalanine"]
view.interactions.hbonds.get_buch_hbonds(name="buch", structure_indices="current")
view.interactions.analyses()  # compact metadata, not expanded occurrences
result = view.interactions.query("buch", structure_indices="current")
result.to_dict()  # selected occurrences, including occurrence_indices
hbonds = view.interactions.add("buch", tag="hbonds", interaction_types=["hbond"])
hbonds.set_color("#34d399")
hbonds.set_radius("0.025 nm")
view.interactions.inspect("hbonds", structure_index=0, offset=0, limit=50)
```

| Method | Current contract |
| --- | --- |
| `analyses()` | Compact named-analysis metadata, including method, units, software and numeric byte count. |
| `get_analysis(name)` | Complete MolSysMT result; a missing name raises `KeyError`. |
| `query(analysis_name, ...)` | Sparse filtering by atom selection, interaction types and local structure indices. Default scope is all structures. |
| `attach(result, name=..., assume_aligned=True)` | Declare correspondence and validate a complete result against the loaded axes. |
| `load(filename, analysis_name=..., name=None, assume_aligned=True, ...)` | Read one named H5MSM analysis, optionally remapping source atom/structure indices. Does not load coordinates. |
| `hbonds.get_buch_hbonds(name=..., ...)` | Buch distance criterion, default H···A threshold `2.3 angstroms`, default visible frame and `pbc=False`. |
| `disulfides.get_disulfide_candidates(name=..., ...)` | Geometric S···S candidates, not topology edits or certified covalent bonds. Default visible frame and `pbc=False`. |
| `delete_analysis(name)` | Explicitly remove scientific data and clear visual undo. |

Queries accept a scalar or a nonconsecutive integer list for atoms and structures,
and MolSysMT selection strings. Indices are local to `view.molsys`; Boolean or
fractional indices are rejected. The default `involving_selection` retains any
participating atom in the selection; `within_selection` requires all participant
atoms inside it; `across_selection_boundary` requires atoms inside and outside
it. `mode="between_selections"` requires disjoint
`selection` and `selection_2`; `exclusive=True` confines all participants to
their union. Composite participants retain their roles and atom groups.
Evaluated frames without observations remain distinct from unevaluated frames.
Query lists deduplicate indices; file remapping can repeat a source structure
to produce separate destination structures.

`occurrence_indices` are references within one version of a complete analysis,
preserved by queries and persistence. Replacement, remapping or a new analysis
version can reassign them. They are not global IDs; observation actions also
check the current analysis signature, query revision and frame.

Explicit `structure_indices=[...]` or `"all"` requests calculation beyond the
visible frame. PBC requires a valid finite box for each requested frame and
preserves the detector's observed image vectors. A failed calculation or import
does not publish an analysis; existing names cannot be overwritten. Independent
attachment/import requires `assume_aligned=True`, including explicit remapping
when atom or structure order differs. Source labels and maps are provenance,
not automatic origin authentication.

Attached results are immutable snapshots for the supported workflow. Ordinary
`apply_system_edit` invalidates their evaluated coverage; explicit
`interactions_policy="preserve"` declares the incoming analyses already valid.
Provider public setters invalidate coverage. Editing raw arrays requires explicit
invalidation; unannounced mutation is outside this contract. There is no automatic
recalculation.
`save_session` preserves complete named results in H5MSM and verifies content
signatures before restoring a view. `save_state` and visual undo do not store
the scientific arrays. Tagged references include the named analysis content signature, filter, style,
layer, visibility and broken state; importing a valid reference to different
scientific data raises before changing the scene. Scientific arrays are stored
once with the molecular system, outside visual history.

Interaction display state uses extension version 2. Version 1 saved query filters
are migrated on import (`incident`, `internal`, `cross`, `between`); old names
are rejected in new public calls, including with `skip_digestion=True`.
Scientific `selection_mode` and `evaluation_mode` are unchanged.

The visual collection follows the other scene managers: `tags`, `count`,
`contains`, `get`, `info`, `records`, `delete`, `clear`, `show`, `hide`,
`show_all`, `hide_all`, `set_tag` and `set_layer_tag`. Each set offers
`set_filter`, `set_color`, `set_alpha`, `set_radius` and `focus`. Visual deletion
keeps scientific data. Referenced analyses cannot be deleted.

The renderer supports the nine exposed families, including compound participant
centroid guides and water-bridge segments. The user guide lists their getters
and geometry. Centroid guides do not replace detector measurements. Unknown
kinds and compound groups split across a periodic boundary remain inspectable
and count as unsupported graphics. Periodic
positions use participant image differences relative to the first participant
and the current frame box; missing required boxes suppress those links.

Live projection retains one frame per set and rejects stale frame/revision
replies. Frames outside the display filter, unevaluated frames, evaluated empty
frames, unsupported graphics and damaged filters have separate statuses.
Projection is refused above 50,000 observations or 8 MiB of serialized geometry
per set/frame. Inspection pages contain at most 200 observations (Studio uses
50); they preserve parallel occurrence identity and unsupported participants.
An inspection reply has a 512 KiB budget, with at most 64 participants and 4,096
participant atoms per observation. Its `evaluation_scope` is a compact count/mode
summary. `query_revision` identifies the filter and analysis content so same-frame
filter edits invalidate old replies. Excluded frames return no observations.

Inspection uses the experimental public `molsysmt.interactions.page@1` codec
through `to_page` when available. It limits copied occurrences and participants
after query construction; query positions, secondary indexes and per-structure
metadata can still consume memory. The older full-codec fallback counts first
and checks a conservative numeric-copy budget. An oversized selection returns
`inspection-limit`, its exact count and an explicit reason instead of silently
truncating results. Neither route bounds process RSS or complete-analysis residency,
or provides public file queries without loading the selected H5MSM analysis.
Large metadata is omitted only
with an explicit inspection-limit reason; `get_analysis()` retains the full data.
Static HTML embeds all requested frame geometry up to a shared 64 MiB export
budget, and raises rather than truncating. Bounded workloads have been qualified
on the public 0.24.0 / 0.23.0 pair; arbitrary sizes and native-GPU throughput
remain uncertified. Scientific inspector
pages require a live Python session; static HTML contains compiled geometry,
not the complete scientific observation table.

The experimental
[`view.interactions.compare_interfaces`](../user/overlays/interactions.md#comparing-two-interfaces)
accepts a primary set tag and a live reference `InteractionSet`.
`group_pairs` is an explicit one-to-one list of loaded group index pairs.
Each input uses its own filter, structure axis and weights. MolSysMT
provides the sparse `temporal_presence` reduction and the `to_page`
occurrence IDs. MolSysViewer joins interchain observations by canonical
group indices, retaining the original measurements and units. It returns
a detached `molsysviewer.interface-comparison@1` dictionary. The operation
leaves both views unchanged. The optional `output_directory` must be new
with an existing parent. It receives `comparison.json` and `contacts.csv`.

The limits are 50,000 filtered observations and 100,000 structures per
side, 100,000 pair-structure entries across both sides and 16,384
participant atoms per page of up to 200 occurrences. The two serialized
files together may occupy up to 64 MiB in Python or 4 MiB in Studio.
Larger exports raise before writing. These limits do not bound resident
memory. The operation retains both analyses and materializes the report.

A structural removal that damages a fixed selection keeps a broken set;
`set_filter` explicitly repairs it. Calculation parameters are immutable:
calculate a new named analysis to change a cutoff. Studio edits styles and
filters with one Apply operation, so no slider-generated history spam occurs.
H5MSM paths address the Python session filesystem; the file form requires an
explicit declaration of atom/structure alignment.

## Internal Python APIs

You can change these without a stability guarantee:

- Most of `molsysviewer._private.*`
- Helper functions inside loaders and shapes modules
- Non-exported functions and private methods (`_name`)

## Python ↔ TypeScript contracts

These are stability-critical:

- MolSys payload schema (Python → JS):
  - top-level `structures` list
  - each structure has `coordinates` (Å), optional `box` as three vectors (Å), optional `time`
  - do not reintroduce legacy names like `positions` or `frames`
- Message protocol (`op` + payload):
  - the TypeScript union type `ViewerMessage` is the contract view
  - changes must be versioned and tested
- Tag semantics:
  - tags must remain stable across regions, layers, and shapes
  - `Layer.set_tag(...)` must keep working across tag renames/merges

See also

- {doc}`protocol_and_payloads`
- {doc}`regions_layers`

## Exports

Preferred export surface:

- `view.export.html(...)`
- `view.export.image(...)`
- `view.export.image_async()` (method) is experimental for live capture
- `view.export.figure(...)`
- `view.export.figure_bundle(...)` to keep the PNG, its observation and
  the corresponding MSV together in a new directory
- `view.export.figure_variants(...)`
- `view.export.figure_publication_set(...)`

The experimental prepared-still workflow uses
`view.export.configure_cycles_still()` (method) and
`view.export.open_linked_cycles_preview()` (method).
`view.export.show_cycles_still()` (method) presents a completed PNG and
its receipt in the live Studio. Use `frozen_geometry=True` when configuring
a trusted structural Blender project from the frozen-scene development
export. The exact source MSV binds the selected trajectory structure and
its baked cuts. The render uses the current perspective camera of the
paused view. Linked previews use the prepared projects with editable cuts.
The last successful render is available as
`view.export.last_cycles_still_observation`. See {ref}`User_Studio_Cycles_Still`.

The experimental `view.export.configure_live_cycles_still()` enables the
same Studio control on a live notebook canvas and prepares the project on
demand. The ZIP contains the captured MSV, the editable Blender project,
the PNG and a receipt. `view.movie.prepare_cycles_async()` uses the Movie
evaluator and renderer barrier to bake an editable project per sample.
Both require an unused destination, a supported structural scene and
external Blender 4.5 LTS with Cycles available. The structural capture
probes the selected executable before acquiring the canvas.
`view.movie.export_cycles_async()` renders that trusted project ZIP to MP4
using Blender CPU and the existing H.264 encoder. You can reopen the ZIP's
source MSV and render without a live canvas. The explicit work directory
holds verified films keyed by the project manifest, Blender executable,
render worker and rendering settings. Blender and FFmpeg's `libx264`
encoder are checked before creating that cache.
`view.movie.configure_structural_cycles()` pins that archive and a Blender
executable for the same action in Studio. The prepared projects can carry
single-atom callouts. The sample receipt records their atom indices,
identities and coordinates, and the encoded manifest adds their projection
through the Blender camera.

The structural Movie producer and receiver share the
`molsysviewer.cycles-movie-projects@1` archive contract. Keep the original
unmodified ZIP and use its `source.msv` to reopen the matching recipe.
An independently edited recipe requires a fresh preparation. The embedded
MSV carries the captured structural scene and Movie for this workflow.
General session persistence follows its own support contract.

The prepared Cycles Movie controls in `view.movie` also remain experimental.
Their 2 and 24 fps profiles require separately prepared samples.

In a live Jupyter notebook use `await view.export.image_async(...)` on
the primary widget. It accepts the image options below and a `timeout`
in seconds (default 5). Pause playback before capture. The operation
yields to the kernel while awaiting scene ownership and a correlated
reply. It rechecks the scene and frame before synchronous validation
and atomic publication. Cancellation before publication preserves the
destination. The method requires a ready canvas. Synchronous
`view.export.image(...)` supports native Qt and headless rendering.
A timeout after dispatch to a live canvas raises an error.

`view.export.image(...)` may receive an explicit `camera_snapshot=...` when the
export should use a saved camera rather than the live current viewport.

`view.export.image(...)` also accepts a first small export-oriented
`preset=...` surface:

- `current`
- `publication-light`
- `publication-dark`

At this stage these presets are intentionally modest. They currently steer only
the background treatment used during the capture itself, and the live viewer
state is restored immediately after export.

For an opt-in progressive still, pass
`illumination={"mode": "ssgi", "iterations": 64, "denoise": True}` to
`image`, `image_async`, `figure` or `FigureSpec`. The iteration count must
be a power of two from 4 to 256. Denoising defaults to true. An explicit
recipe on `figure` overrides the one in its spec. An omitted option
inherits the spec if present and otherwise leaves the ordinary PNG
unchanged. See the [notebook example](../user/cookbook/figure_export_workbench.md#try-progressive-lighting-in-python).
Increase the live timeout to allow for tracing. Pass the same spec to
`view.set_figure_spec` to project it into Studio. Its optional
`figure.illumination` field travels with saved workbench state and sessions.
An ordinary spec clears the option. Direct image calls still require an
explicit choice. Remote worker downloads cannot confirm SSGI and reject it.

An illuminated PNG carries an iTXt field named `MolSysViewer illumination`.
Its JSON contains the normalized `requested` recipe and the renderer's
`actual` result with completed iterations, `schedule` and `sample_level`.
The latter describes the sampling setting preserved on the pass. Mol*
uses it to choose camera jitter during tracing. It is independent of
the requested iteration budget and output scale.
Unsupported hardware, missing confirmation or incomplete rendering fails
the export before publication. The setting applies only to the still.

`view.export.figure(...)` is now the first explicit figure-oriented wrapper above
raw image export. It currently provides:

- stronger default `scale`
- a `background=...` surface (`white`, `dark`, `transparent`, `current`)
- figure-oriented preset defaults
- an optional reusable `figure_spec=FigureSpec(...)` recipe layer
- `FigureSpec.from_view(...)` to capture the current camera into a reusable
  recipe
- `FigureSpec.with_overrides(...)` to derive small recipe variants without
  mutating the original
- `FigureSpec.build_variants(...)` to expand a named batch of figure recipes
- `view.export.figure_variants(...)` to materialize those named recipes into a
  directory in one pass
- `FigureSpec.build_publication_variants(...)` to get the standard small
  `light` / `dark` / `transparent` publication bundle
- `view.export.figure_publication_set(...)` to export that standard bundle in
  one call

The growing Python API also exposes `molsysviewer.PublicationSpec`.
`compose()` accepts prepared layers. `compose_views()` freezes two or four
distinct named molecular members of an offline `msv.Viewer` in the supplied
order. Each call produces an immutable proof with `info()` and `render()`.
The prepared-layer receipt retains `molsysviewer.publication-proof@1`.
Named panels use `molsysviewer.publication-panels@1`, with per-panel
structure and source maps, frame index, camera, scale, legend and raster
hashes. The synchronous call uses temporary MSVs and one headless backend.
The original project and its last saved checkpoint stay unchanged.
`review_views()` reports content limits without launching a renderer.
`compose_views()` defaults to native capture. Selecting `renderer="cycles"`
uses the same detached draw to request a structural mesh with the print
camera. Live structural captures still require perspective. A new
`bundle_path` publishes a `molsysviewer.publication-bundle@1` ZIP
without replacing an existing file. `PublicationSpec.replay_views()`
validates the receipt and recomputes the grid from the embedded MSVs.
Replay pins the original headless backend and, for Cycles, the Blender
binary digest. Only local configuration supplies the executable path.
The returned receipt distinguishes panel, full-page and runtime matches.
See {ref}`User_Cookbook_Figure_Export_Workbench` for a runnable comparison.

`view.set_figure_spec(figure_spec=FigureSpec(...))` connects a Python figure recipe
to the controls in **Studio → Export** and stores its settings for HTML replay.
The panel exposes the style preset, resolution scale, transparent background
and lighting. Editing lighting requires a live Python session.

`view.export.html(..., shared_runtime=...)` is a public, user-facing export mode.
It must remain reproducible.

## Standalone 0 bridge

The local standalone bridge remains **experimental in 1.0**. Its launchers and
host APIs are distributed for evaluation, without a 1.0 support or compatibility
promise. `view.export.html(...)` remains a supported export format; producing
an HTML artifact is distinct from supporting an interactive standalone host.

The current bridge is intentionally small:

- `molsysviewer.build_standalone0_html(...)`
- `molsysviewer.launch_standalone0(...)`
- `molsysviewer ...`
- `python -m molsysviewer.standalone ...`

The public Conda `0.23.4` package omits the three `molsysviewer*` console
launchers on Windows. The Python modules remain installable there; see
[`#101`](https://github.com/uibcdf/molsysviewer/issues/101) for the exact
installed-package verification required before claiming repaired launchers.

These surfaces should be treated as a host-facing bridge built on top of the
existing standalone HTML export path, not as the final standalone product.

The first Qt-host prototype now also exists as an explicit experimental surface:

- `molsysviewer.create_standalone_qt0_window(...)`
- `molsysviewer.launch_standalone_qt0(...)`
- `molsysviewer-qt ...`
- `python -m molsysviewer.standalone_qt ...`

For development, this prototype requires `PySide6` with Qt WebEngine. The
current Linux Conda candidate uses matching `pyside6`, `qt6-webengine` and
`qt6-positioning` 6.11.2 from conda-forge. The UIBCDF binding family remains
an explicit rollback option through `MOLSYSVIEWER_QT_BINDING=uibcdf`. See
`devguide/standalone_supported_environment.md` for the full recipe and the
distinction between runtime-tested and solver-only platforms. The official
Intel-based macOS is outside the supported matrix (`uibcdf/molsyssuite#59`);
the standalone Qt host has no certified macOS arm64 runtime yet.

This should still be read as:

- a thin host prototype
- not the final standalone host
- not a second viewer/runtime

Its current purpose is to prove that the existing standalone/runtime path can
live inside a real app window without forking viewer semantics.

### Experimental remote-session surface

Remote-session entrypoints remain in the distribution only as an **unsupported
post-1.0 preview**; they are not certified by the 1.0 release gate:

- `molsysviewer-server ...`
- `molsysviewer-qt --connect SESSION_URL`
- `molsysviewer.remote.RemoteSessionService` and the supporting remote module

They are suitable for evaluation, but not a supported 1.0 workflow. In particular,
hosted client-rendering and managed server-GPU E2E certification are deferred.
Their Python signatures, CLI options, wire protocol and deployment model do not
yet carry the compatibility guarantee of the stable public API above. The
single Python mutation authority, explicit `client`/`server` rendering
placement, credential handling and client/server filesystem boundary are
architectural invariants, not experimental shortcuts.

If you change:

- the runtime URL logic,
- the initial message replay behavior,
- or popup synchronization,

you must validate the docs-lite output.

## Canvas UX modes

`viewer_mode="standard"` is the default; `viewer_mode="cinema"` hides the
controls until needed. Explicit overrides remain available:

```python
view = View(controls_mode="compact", panel_mode_style="floating")
```

- `controls_mode="compact"`: compact panel, fullscreen, popup and Help icons.
  Scene actions are under **View** in the canvas context menu.
- `controls_mode="cinema"`: unobstructed canvas with keyboard and reveal access.
- `panel_mode_style` independently chooses drawers or the shared floating/docked
  panel architecture; its default follows `viewer_mode`.

Classic text controls and the Classic viewer preset are retired before 1.0.
New public calls reject `"classic"` and the former viewer/controls names
`"integrated"`/`"minimal"`. Historical frontend UI projections and stale
configuration normalize to the current standard/compact experience. Independent
panel-layout choices, including `"drawer"` and `"integrated"`, remain available.

## Panel Mode

The current pre-`1.0` shared panel-mode entrypoint is:

- `view.set_panel_mode(...)`
- `view.set_workspace(...)`
- `view.set_workspace_panel(...)`
- `view.get_panel_mode_state()`
- `view.workspace_catalog()`
- `view.workspace_panels(...)`
- `view.workspace_sections(...)`
- `view.workspace_runtime()`

This API is intentionally small:

- `panel="navigate"` opens Studio and `panel="addons"` opens Add-ons
- `expanded=False` collapses the current panel-mode surface
- `panel=None` lets the frontend reuse its remembered last panel when opening
- `workspace="core"` selects the native workspace
- other workspace ids select the corresponding add-on workspace when available
- `view.set_workspace_panel("topo", workspace="topomt")` lands directly on a
  local workspace panel from Python/notebook code
- `view.get_panel_mode_state()` returns the last panel/workspace state reported
  by the frontend runtime. With the default two drawers, a close from
  either handle emits one `panel_mode_state` with `panel: null` and
  `expanded: false`. Switching directly reports only the destination.
- `view.workspace_catalog()` returns the effective workspace list visible to the
  view, including `Core`
- `view.workspace_panels("topomt")` returns the local panel stack for that
  workspace
- `view.workspace_sections("topomt")` returns the visible workbench sections
  for that workspace
- `workspace_catalog()`, `workspace_panels(...)`, and `workspace_sections(...)`
  also reflect the current runtime view of the shared workspace model when the
  frontend has already reported state
- `workspace_runtime()` returns a single notebook-facing snapshot combining:
  runtime state, effective workspace catalog, the current workspace record, the
  current local panel stack, the current active panel record, and the current
  workspace sections

This small surface matters especially for notebook usage:

- it gives Jupyter users an explicit Python control door into the shared
  panel/workspace runtime
- it avoids requiring mouse-only navigation for workspace changes
- it also lets notebook code drive the local panel stack of larger add-on
  workspaces


### Prefix additions and new structure origins

A reviewed provider may use `axis_growth="atoms"` or `"structures"` with an
integer nonnegative `added_count` in its execution plan. Native prefix identity
is an explicit provider declaration; matching counts are not identity evidence.
The other axis must remain unchanged. New atoms have unmapped upstream origins.
`structure_index_map` entries may be `None` to declare new positions explicitly;
known source runs remain sparse and retain their original indices. Composed
pending edits may subsequently retain, remove or reorder those positions.

Per-structure shapes and trajectory cards reject new origins before scientific
execution because the host cannot invent their new values. Static atom-anchored
shapes and explicit existing-structure filters retain their meaning. Source
analyses, evaluated universes and newly unevaluated structures remain the
scientific owner's responsibility. The host neither merges nor recalculates them.

Live adoption checks coordinate presence with one atom/structure query before
creating a lazy projection, without scanning a complete edited trajectory. A
valid native coordinate-free result remains available independently; an in-place
operation that drops coordinates can complete science but fail synchronization.
`SystemEditSyncError` preserves that distinction. Expert callers can supply the
missing scientific data and retry synchronization, or explicitly replace the
system. A potentially partial native write remains uncertain and requires
replacement; retry must not rerun science. This source capability does not change
published package floors or qualify every scientific mutation.
