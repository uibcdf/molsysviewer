# Regions and layers

This page documents regions, layers, tags, and visibility semantics.
These concepts are user-visible and must remain stable.

## Naming and concepts

- **Region**: a structural subset identified by `tag` (user-provided or auto). Its provenance recipe is primary; `atom_indices` is the cached result of the last evaluation.
- **Layer**: a tag-based group for non-structural visuals (shapes/overlays).
- If you do not pass a tag, MolSysViewer assigns an auto-tag (`region1`, `layer1`, ...).

## Python API (sketch)

- `view.regions.add(selection, tag=None, representation=None, **repr_params) -> Region`
- `view.layers.add(tag, *, kind=None, meta=None) -> Layer`
- Public registries: `view.regions` / `view.layers` (example: `view.regions["set1"].hide()`).
- `Region`: `set_representation(...)`, `reset_representation()`, `hide()/show()`, `enable()/disable()`, read-only `enabled`, `focus()`, `show_only()`, `delete()`, complements (`new_complementary_region()`), boolean composition, and `mode`/`provenance` metadata.
- `Layer`: `hide()/show()`, `delete()`, `set_tag()` (and possibly `merge()` in the future).
- Whole: `view.whole` (`set_representation`, `reset_representation`, `set_color`, `set_color_scheme`, `reset_colors`, `hide()/show()`, `focus()`), not deletable and not retaggable.
- Region builders on the viewer: `make_regions_by(element=...)` with `element in {"chain", "molecule", "entity"}`.
- Complements: `view.regions.add(..., complement_of_regions=["tagA", ...] | "all")` computes complements in Python.

## Tagging policy

- User-provided tags remain the strongest source of truth and must be preserved exactly unless a collision must be resolved.
- Auto-generated fallback tags remain sequential for ad hoc objects (`region1`, `layer1`, ...).
- For viewer-generated semantic regions such as `make_regions_by(element="chain" | "molecule" | "entity")`, the tag should be derived from a human-readable MolSysMT label when possible and then sanitized to a stable tag token.
- Preserve semantic clarity in generated tags: concise chain labels can stand alone (`A`), while broader classes should keep an element prefix (`molecule_peptide_0`, `entity_peptide_0`) to avoid ambiguity.
- If two generated tags collide, resolve the collision deterministically with suffixes such as `__2`, `__3`, ...
- Automatic load-source regions preserve the trimmed source label, including
  Unicode, spaces and punctuation; their tags are readable names, not filename
  tokens. Batch and progressive loading use the same rule and collision suffixes.
  Existing saved tags and region UIDs are preserved when a session is reopened.
- Generated tags must be replay-safe and merge-safe: they should survive rebuild/export/replay and later multi-view composition without ambiguity.

## JS responsibilities

- Source of truth for Mol* refs:
  - regions: `tag -> { componentRef, reprRefs[], atomIndices[], selection, hidden, enabled }`
  - layers: `tag -> { refs, kind/meta }`
- whole reps: `globalReprs` internally, exposed through `set_whole_representation`, `show_whole`, and `hide_whole`.
- Handlers: create/set/show/hide/delete region; same for layers; set/hide/show whole; clear/reset/load cleans registries and notifies Python.
- Each canvas confirms region creation with `region_ack` and deletion with `region_deleted`. Python owns the region's lifetime, selection and membership. A delayed confirmation can refer to an earlier use of the same tag. Layers and registry clears have their own acknowledgements.
- Shapes: are tagged and registered as layers via `tagIndex`.

## Visibility (whole vs regions vs display)

- `region.hide()/show()`: requests hiding/showing its own/inherited representations and masks/releases its atoms on Whole in every representation state while enabled. Other region representations and overlays remain independent. Overlapping enabled hidden regions retain their own Whole constraints. Neither operation enables a disabled region or changes Whole's global visibility.
- `region.disable()/enable()`: suspends/reapplies its visual configuration, including owned colors and Whole masks, while preserving its hidden request, identity, selection and style. Disabled regions remain available for queries and derived recipes. `enabled` is independent of retirement; `visible` reports `enabled and not hidden`. State/session/history, transfer and popup/static projection preserve both flags; older documents default to enabled. Studio offers Enabled separately and disables Hide/Show while suspended.
- `whole.hide()/show()`: affects only the baseline representation. It does not touch region visibility; regions in state None disappear because they have no own visual.
- `view.show()` displays the notebook widget. It does not change whole or region visibility. There is no viewer-wide `hide()` or atom mask; visibility belongs to scene objects that can be saved and replayed.
- `region.show_only()`: hides other regions and preserves a durable isolation choice on the selected region. Without a representation it activates whole and masks the complement; with Own/Inherit it masks whole entirely. Restore uses the saved choice without re-hiding later regions or changing saved whole visibility. Ordinary show/hide releases isolation as specified in `devguide/scene_contracts.md` §A.4.

Reference flows

1) Hide whole before first show
```python
import molsysviewer as msv

view = msv.demo["1TCD"]
view.whole.hide()
view.show()  # regions may be created; whole stays hidden
```

2) Hide one region and preserve it across redisplay
```python
import molsysviewer as msv

view = msv.demo["1TCD"]
r1 = view.regions.add("chain_id == 'A'", representation="sticks")
r2 = view.regions.add("chain_id == 'B'", representation="sticks")
r2.hide()
view.show()  # displaying the widget does not change either region
```

3) Hide every structural scene object and restore only what should be visible
```python
view.whole.hide()
view.regions.hide_all()
view.whole.show()
r1.show()
```

## Whole presets and tags: collision risk

The “whole vs region” split assumes that baseline representations do not reuse region tags.
If a custom whole preset creates representations tagged with the same tag as a region, those reps can be treated as “region reps”.
That can cause operations such as `whole.hide()` to miss them.

Recommendations

1. For whole presets, do not assign region tags. Use `tag="whole"` or no tag.
2. If you need to apply a preset to a specific region, use `region.set_representation(preset=...)`, not `whole`.
3. If you inherit from a Mol* preset and add rules, avoid tags that collide with region tags.

## Ideas

- Helpers: `get_region/get_layer/list_*`; a lightweight inspector for regions/layers and visibility.
- Preserve whole style across `load`.
- JS handler for selection strings when `atom_indices` are missing.
- JS → Python events if reps are modified outside the Python-driven flow.
- Representation coexistence modes: `replace` / `exclusive` to avoid overlaps.
- Complement validation when `atom_indices` are not yet known (acks).
- Sync the visibility mask with regions if the user called `whole.hide()` first.
