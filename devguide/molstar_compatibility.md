# Keeping MolSysViewer compatible with official Mol*

**Implemented on the 5.13.1 source line.** Use one npm dependency and its
lockfile. The runtime, unit tests and browser harness all use
[the same esbuild plugin](../molsysviewer/js/scripts/molstar-compatibility.mjs).
The plugin makes local edits in memory while bundling. Other applications
can use the original installation. No developer has to patch an npm tree,
carry a private distribution or keep a second source checkout.

## Where a change belongs

1. Keep scientific identity, coordinates, selections and reproducible scene
   choices in the [owning component](core_and_addon_boundary.md). For example,
   the capped peptide is one molecule even if a renderer infers a ligand
   from the first residue. A presentation preference belongs to MolSysViewer.
2. Prefer public Mol* APIs. A representation, color theme or behavior can
   register with the existing plugin instance and release its listeners
   and resources on disposal. Test independent instances and reopening.
   Keep UI policy outside the provider. An optional scientific add-on
   uses the MolSysViewer add-on contract. It need not ship its own Mol*.
3. If a private read is essential, isolate the types and access inside
   `src/plugin/` and register the reviewed files. Preserve upstream bytes
   when a read suffices. Keep native details out of the Python API,
   observation records, session files and portable scenes.
4. Reserve a source edit for a demonstrated provider problem or a measured
   capability gap. First retain the unmodified control. Keep one removable
   module per change under `molsysviewer/js/scripts/molstar/`. Avoid global
   prototype changes, install hooks and implicit resolution aliases.

## Build inventory

Each ID selects `scripts/reviewed-<id>.json` under `molsysviewer/js/`.
It records the issue, version and SHA-256 of the relevant installed files.
All sixteen entries are active. This table covers this builder's scope.

| ID | Effect and check | Retire when the official package passes the control |
| --- | --- | --- |
| [component-cache](../molsysviewer/js/scripts/molstar/component-cache.mjs) | Use weak keys only for the BasicData component-name cache. Compare [native chemistry and release of input buffers](molstar_component_cache_compatibility.md). | Unmodified readers release the tables and buffers and preserve the component map. Track [#37](pending_proposals/molstar_component_cache_upstream_followup.md). |
| [picking-readiness](../molsysviewer/js/scripts/molstar/picking-readiness.mjs) | Finish a pending read on a synchronous pick even when the scene is clean. Retire the fence and reject old callbacks on [viewport or pick-ratio changes](archive/pending_pick_resize.md). Run `native-picking-readiness` with independent canvases. | A synchronous pick during a pending read returns the expected hit, including after a frame change. Resize never reads the previous layout, consumes a replacement request or raises a GL error. |
| [pick-fence](../molsysviewer/js/scripts/molstar/pick-fence.mjs) | For an unchanged screen pick, allow a delayed fence to complete across fast polls. The pick helper in the previous row passes the scene validity flag. Run `native-picking-readiness` and `tctim-hover`. | Both native spheres and the first real pointer hit on cold TcTIM survive slow readback. Check termination on failure and remove the corresponding helper argument together with this entry. Track [#39](https://git.uibcdf.org/MolI/molsysviewer/issues/39). |
| [pick-linking](../molsysviewer/js/scripts/molstar/pick-linking.mjs) | On a native request for pick programs with parallel compilation, submit all pending pick links before the first location lookup. Check synchronous and asynchronous identification, motion, background and first atom. | The official provider submits the full set before waiting and preserves first-hit identity without interrupting rotation. Compare the [two WebGL routes](performance/tctim_pick_linking_20261216.md#native-control) under [#39](https://git.uibcdf.org/MolI/molsysviewer/issues/39). |
| [hover-target](../molsysviewer/js/scripts/molstar/hover-target.mjs) | Resolve a pending screen hover at the current pixel. Invalidate on exit and drag. Check re-entry and keyboard modifiers in `native-picking-readiness`. | Stock Mol* matches every hit to the latest pointer on the [sphere and TcTIM](performance/tctim_pointer_20261216.md), including over empty space. Remove the adapter and its review, retaining the browser guard under [#39](https://git.uibcdf.org/MolI/molsysviewer/issues/39). |
| [image-assets](../molsysviewer/js/src/plugin/image-assets.ts) | Verify only. Wait for both SMAA textures on the image pass and on the separate marking pass when active. Run `studio-image-export` including the first marked image, cancellation and retry. | The native readiness signal covers completed uploads for both passes and matching first export pixels. |
| [image-illumination](../molsysviewer/js/src/plugin/image-illumination.ts) | Verify only. Check the final image pass, native progress and ray schedule on [181L](performance/181l_illumination_api_20261217.md). | A supported public capture API confirms the actual path and completed iterations with reproducible ray settings. Check cancellation, unsupported requests and ordinary recovery under [#39](https://git.uibcdf.org/MolI/molsysviewer/issues/39). |
| [marking-preparation](../molsysviewer/js/scripts/molstar/marking-preparation.mjs) | Add a local method to reserve the SSAO overlay program. [Studio](../molsysviewer/js/src/plugin/prepare-marking.ts) decides when to call it. | Use a native preparation path after checking [cold hover, repeated opening, resource lifetime and image equivalence](performance/hp35_preparation_20261216.md). |
| [marking-depth](../molsysviewer/js/scripts/molstar/marking-depth.mjs) | Sample depth before the conditional in the marking mask. Keep the depth comparison conditional. | Repeat [#433](archive/first_selection_vulkan_context_loss.md#resolution) with the stock package. Require the one-atom control, live Jupyter captures and the two-atom pixel comparison with depth testing enabled and disabled. |
| [animation-variants](../molsysviewer/js/scripts/molstar/animation-variants.mjs) | Backport the vertex guards from [Mol* 4937a3ff2](https://github.com/molstar/molstar/commit/4937a3ff2121bfda859dfe3f2ba5967cd2840f6f). Skip inactive wiggle and tumble in static programs. Preserve layer-only motion and global pause. | Retire the three edits together once a supported package passes the [six-state comparison and cold mark check](performance/tctim_marking_20261216.md) under [#39](https://git.uibcdf.org/MolI/molsysviewer/issues/39). |
| [pending-programs](../molsysviewer/js/scripts/molstar/pending-programs.mjs) | Only submit unfinished graphics programs with live users. Retain the cached object and schedule it on reacquisition. | [Two owners, both drivers and HP35](performance/shared_programs_20261216.md) preserve picks, restore pixels, release the last program and skip unused links. Track [#39](https://git.uibcdf.org/MolI/molsysviewer/issues/39). |
| [depth-levels](../molsysviewer/js/scripts/molstar/depth-levels.mjs) | Release superseded Hi-Z textures and framebuffers during a context reset. Run `group-panel-interaction` and the [HP35 restore pair](performance/hp35_preparation_20261216.md#depth-resources). | A supported native context restores twice with stable counts and matching draws and picks. |
| [cylinder-interior](../molsysviewer/js/scripts/molstar/cylinder-interior.mjs) | Backport Mol* 30d4104df with the installed depth convention. Choose the body or end before clipping the interior. | Native [first use and depth](performance/181l_interior_20261217.md) preserve the speedup, both ends, mixed shapes, selections and restored images. |
| [clip-state](../molsysviewer/js/scripts/molstar/clip-state.mjs) | Keep clip uniforms, count and variant together through a representation update. Check the [forced draw](performance/181l_interior_20261217.md#a-draw-during-clip-removal) and `native-picking-readiness`. | Native WebGL renders the committed state during add, invert and removal without empty uploads, invalid values or stale clips after commit. Review the upstream layout before proposing a fix. |
| [section-progress](../molsysviewer/js/scripts/molstar/section-progress.mjs) | Start the data tree progress interval when moving an existing structural cut. Check `channel-profile`, ordinary progress and the [181L drag](performance/181l_clip_cost_20261217.md#verified-motion). | Native progress no longer yields on the first fast visual, or a public option controls that interval. Repeat pointer, final release and cancellation controls under [#39](https://git.uibcdf.org/MolI/molsysviewer/issues/39). |
| [cylinder-near](../molsysviewer/js/scripts/molstar/cylinder-near.mjs) | Adapt Mol* 59fa18bd3 to the 5.13.1 near plane. Leave analytical fragment depth in charge of rejection. | Native cylinders pass [tight camera limits](performance/181l_interior_20261217.md#tight-camera-limits) with both projections and real near and far exclusion. |

The builder checks version and inputs before bundling, including paths
absent from a small entry point. It verifies the resolved file and hashes
the exact bytes used again on load. Multiple entries can review the same
file if their hashes agree. Only one entry may edit it. A single review
can own coupled changes to several files, such as the values, schema and
shader for animation. Every target must be listed exactly once in the
adapter and covered by its own manifest. Each replacement
must match exactly once. A mismatch stops the build for review. The
[guard tests](../tests/test_molstar_compatibility.py) cover missing files,
changed bytes, a second provider, changes during a build, a conflicting
review and an ambiguous anchor.

The [HP35 experiment](performance/hp35_variants_20261216.md#unused-marking-programs)
used a temporary weak map. The reviewed implementation keeps the count on
the cache entry inside `createResources`. Only this adapter changes
`resources.js`. The animation guards can be retired independently.
Keep [the shared program control](reporting_protocol.md#native-picking-readiness-browser-guard-profile)
when reviewing either change.

Two [isolated HP35 pilots](performance/hp35_async_20261216.md)
deferred shader acquisition until link time. Deferring every variant
slowed a paused pick. Deferring depth, emissive and tracing delayed
those passes on first use. Keep both out of the build inventory.
When a supported package changes shader acquisition, rerun the
interruption, paused picking and optional pass controls together.

The [single-plane experiment](performance/181l_clip_20261217.md)
reduced the cold first pick on cylinders. Switching from a plane to
a sphere required three new program links. Keep the pilot outside
the inventory. A [section-specific pilot](performance/181l_sections_20261217.md)
preserved the untagged switch but needed three new links for mixed
objects. The [interval experiment](performance/181l_sections_20261217.md#reusing-ray-intervals)
keeps the general programs and changes shared shader code. Neither
is enabled. Retain the one- and two-plane motions, mixed clips,
normalization and context recovery checks for further comparisons.

## Upgrades and upstream work

The three [181L controls](performance/181l_interior_20261217.md)
are tracked under [#39](https://git.uibcdf.org/MolI/molsysviewer/issues/39).
Retire them independently. The fragment and vertex adapters share
read-only witnesses. Each owns one distinct shader. Upstream
`master` uses reversed depth and different clip uniforms. Run the
native controls against the selected package before carrying any
of the adapters forward.

For each candidate inspect the official package, matching tag and current
upstream work separately. Record branch, commit and artifact digest.
For auxiliary probes use [the explicit provider builder](../molsysviewer/js/scripts/build-molstar-probe.mjs)
and verify consumed bytes. Run the smallest native control first. Reapply
only changes still needed, review each file and repeat the affected real
workflows. Delete the module, review entry, manifest and optional caller
when the replacement passes. Keep the behavioral regression test.
Version numbers and matching individual files alone cannot qualify a
package. See [#39](pending_proposals/qualify_molstar_5_13_1_pre_1_0.md)
for host and installed-artifact work.

Propose portable fixes upstream with a minimal example using stock Mol*,
the affected versions, a failing test and a narrowly scoped change.
Check open and closed work first and contribute to an existing report
where possible. Discuss public hooks before generalizing a Studio-specific
optimization. Keep local policy and chemical interpretation here.
External publication requires the maintainer's authorization.

### Component cache review on 2026-12-27

Mol* merged [#2118](https://github.com/molstar/molstar/pull/2118)
as [51e60324](https://github.com/molstar/molstar/commit/51e60324c52c8fddf0c14c9478e968078e8dfe81)
on December 21. For mmCIF input without component rows, the
[component reader](https://github.com/molstar/molstar/blob/f8aeb7fad86d44099d7c17647257e206aac4ba0c/packages/model/src/formats/structure/basic/properties.ts#L191)
now caches component names using
[weak object keys](https://github.com/molstar/molstar/blob/f8aeb7fad86d44099d7c17647257e206aac4ba0c/packages/core/src/util/memoize.ts#L41-L42).
The [regression](https://github.com/molstar/molstar/blob/f8aeb7fad86d44099d7c17647257e206aac4ba0c/packages/model/src/formats/structure/_test/mmcif-model.test.ts#L84-L94)
checks whether the coordinate column becomes collectible. These are
source observations at upstream `master` `f8aeb7fa`. The local Mol*
inspection checkout still had the older `master` and tag recorded below.

The [npm registry](https://registry.npmjs.org/molstar/5.14.0)
still offered 5.14.0 as latest, published on December 12 from
`1c8f9006168ce7a4d0e4fa590a4d413ec13eead7`. After checking its
tarball against the registry SHA-512, the two relevant files matched
the installed 5.13.1 bytes exactly.

| npm path | SHA-256 in both versions |
| --- | --- |
| `lib/mol-model-formats/structure/basic/properties.js` | `21f1c7480f359e11a06321d2b83d9f037226018ca2b5e38fb0402ac586ea8e34` |
| `lib/mol-util/memoize.js` | `03670cf930dc4e8e98ab92f84e5b3aa51d7b5f5f035e499bcf9648e1cacafc03` |

Both published readers still call `memoize1`, backed by a strong
`Map`. Keep the 5.13.1 adapter. For [Forgejo #37](https://git.uibcdf.org/MolI/molsysviewer/issues/37),
apply the [native replacement checks](pending_proposals/molstar_component_cache_upstream_followup.md#how)
to the first suitable published artifact with the correction.

### Review on 2026-12-16

The installed runtime is npm 5.13.1. The separate inspection checkout was
`master` at `3e4c9b428bbad63f6719e007d5468bd69260eebf`, with local tag
`v5.13.1` at `a4e9cc79415213263090ee47bf380d2a33e0118e`. Neither selected
the runtime. The [5.14.0 registry artifact](https://registry.npmjs.org/molstar/5.14.0)
matched the registry SHA-512 and reported gitHead
`1c8f9006168ce7a4d0e4fa590a4d413ec13eead7`. All nine files compared
in [the recorded sample](performance/hp35_preparation_20261216.md#reproduction)
matched the installed bytes. No upgrade was made.

* **Cache.** The [development audit](https://github.com/molstar/molstar/blob/e6918d9ee9a7e165e648e7936cc1973113677c5a/.v6/perf-audit-3/bugs.md#L37)
  already records the problem. The inspected [reader](https://github.com/molstar/molstar/blob/e6918d9ee9a7e165e648e7936cc1973113677c5a/packages/model/src/formats/structure/basic/properties.ts#L189)
  still uses [a strong map](https://github.com/molstar/molstar/blob/e6918d9ee9a7e165e648e7936cc1973113677c5a/packages/core/src/util/memoize.ts#L29-L30).
  Keep the existing follow-up.
* **Depth.** The [5.14.0 reset](https://github.com/molstar/molstar/blob/1c8f9006168ce7a4d0e4fa590a4d413ec13eead7/src/mol-canvas3d/passes/hi-z.ts#L517-L525)
  discards the level list before rebuilding. This is the first candidate
  for a small upstream report if 5.x fixes are accepted. The
  [development implementation](https://github.com/molstar/molstar/blob/e6918d9ee9a7e165e648e7936cc1973113677c5a/packages/graphics/src/canvas3d/passes/hi-z.ts#L773-L785)
  has a different lifecycle. Establish its behavior independently.
* **Interactions.** Development has [explicit pending picks](https://github.com/molstar/molstar/blob/e6918d9ee9a7e165e648e7936cc1973113677c5a/packages/graphics/src/canvas3d/helper/pick-helper.ts),
  [canvas preparation](https://github.com/molstar/molstar/blob/e6918d9ee9a7e165e648e7936cc1973113677c5a/packages/graphics/src/canvas3d/canvas3d.ts#L1253)
  and [marking preparation](https://github.com/molstar/molstar/blob/e6918d9ee9a7e165e648e7936cc1973113677c5a/packages/graphics/src/canvas3d/passes/marking.ts#L151).
  These are source observations. Run the controls before proposing
  equivalent APIs or dropping local adaptations.
* **Line geometry.** The [second GPU comparison](performance/water_lines_20261216.md)
  supports a 5.x experiment only. The standalone control shows a
  lower median and inconsistent p95. The inspected
  [development builder](https://github.com/molstar/molstar/blob/3e4c9b428bbad63f6719e007d5468bd69260eebf/packages/graphics/src/geo/geometry/lines/lines-builder.ts#L29-L61)
  already packs two four-float records per line after `4937a3ff2`.
  The experimental 5.x code writes four copies into separate buffers.
  Keep the experimental line writer out of the build. Reuse the geometry and
  picking checks when evaluating a new layout. No upstream report
  has been submitted for this experiment.
