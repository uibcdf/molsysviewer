# MolSysViewer rendering work plan before 1.0

**Approved scope, December 15, 2026.** Phase 0 is in progress. All seven
feature phases remain in scope. Explore a molecule at interactive speed,
turn a discovery into a figure or film without leaving MolSysViewer, and
let a colleague reopen the exact scientific state behind it. Speed, visual
quality, scientific accuracy and reproducibility each need their own evidence.

**[0b is in progress](#start-here).** The [first increment](#0-reliable-exports-and-baseline-measurements)
protects ordinary live PNG replies and producer precision. The
[181L baseline](performance/rendering_181l_20261215.md) now measures the
ordinary image and its recovered scene. New rendering controls and performance targets
remain proposals. Keep the default renderer, dependency list, release
gates and tag schedule unchanged. Follow the
[scope expansion plan](pre_1_0_expansion_work_plan.md) and the
[candidate checklist](checkpoints.md#candidate-acceptance-checklist).
Track [Movie #34](https://git.uibcdf.org/MolI/molsysviewer/issues/34),
[moving capture #35](https://git.uibcdf.org/MolI/molsysviewer/issues/35) and
[Mol* #39](https://git.uibcdf.org/MolI/molsysviewer/issues/39) separately.

## What the scientist sees

Select the 181L cavity, cut the protein and rotate it in Mol*. Open
**Render** in Studio, choose a style and see the current framing at print
size. Switch between the live image and a rendered result, compare them
side by side or drag a divider across the same framing. Save the figure,
send the same composition to Movie or open an editable copy in Blender.
Every control should have a Python equivalent. These are proposed workflows.

**Blender is an optional external application.** Keep the rendering controls,
job handling, scene export and a small Blender adapter in MolSysViewer,
following the [visualization boundary](core_and_addon_boundary.md).
Ship the adapter with MolSysViewer so users need no separate scientific
add-on or Blender plug-in. Launch the selected Blender executable in the
background with a project-owned script. Keep Blender's Python environment
inside that process. Evaluate MolecularNodes separately for richer editing.

| User choice | Where it runs | What comes back |
| --- | --- | --- |
| Explore, pick and make a Mol* figure | Existing interactive or headless Mol* route | Immediate navigation and PNG, including the proposed lighting option |
| Hand off a scene | MolSysViewer writes portable data without Blender | A versioned package for a machine with Blender and the reviewed importer |
| Edit in Blender | Blender imports the package and saves the project | A self-contained `.blend` file for further work in Blender |
| Render with Cycles | Local Blender worker on a selected CPU or GPU | A still inside MolSysViewer in phase 4, an image sequence or video in phase 5 |
| Preview while editing | Mol* handles gestures and picks while Blender refines the settled view | A linked preview in phase 6 that identifies its frame and any pending changes |

Opening a session or viewing a completed image must work with Blender
absent. Explain how to enable unavailable choices. Run Blender only on
explicit request. Keep the selected engine and device visible. Offer CPU
if a requested GPU is unavailable and wait for the user's choice. In
unattended runs, follow only a fallback policy declared in the recipe.
Editing a copy in Blender leaves the molecular system unchanged.
Use the live Mol* pane for picking and the [per-view selection contract](interaction_targets_and_selection.md#canvas-picking)
for scientific membership, including explicit mappings across panes.
An old preview must be visibly stale and cannot supply a new atom pick.

## Delivery order

| Phase | Deliverable | Depends on | First acceptance case |
| --- | --- | --- | --- |
| 0 | Reliable capture, render records and baseline measurements | Existing capture and figure paths | Only request B can publish B's PNG after A times out |
| 1 | Progressive Mol* lighting | 0 | Restore the original 181L image after a lit capture |
| 2 | Publication styles and multi-panel figures | 1 | Reopen a TcTIM figure with its settings and observations |
| 3 | Portable scene and editable Blender project | 0 and the first frozen 181L scene | Reopen and invert the cut with both mouths intact |
| 4 | Cycles stills and in-app comparison | 2, 3 | Inspect the same framing from CPU and physical GPU inside MolSysViewer |
| 5 | Resumable Movie rendering | 4 and the Movie evaluator | Decode a timed ligand sequence and verify each sampled state |
| 6 | Interactive Blender preview | 4 and the frame identity checks from 5 | Scrub, cancel, reconnect and close without stale results or orphan workers |
| 7 | WebGPU and native GPU comparison | 1, 2, 4 and the timing controls from 5 | Render and pick a real scene, measure quality and cost, recover from device loss |

Start profiling the current renderer and checking hardware in phase 0.
Run scene transfer alongside phases 1–2. Start preview interaction design
with the first Cycles still. Keep the Mol* and Blender paths usable while
the WebGPU prototype evolves. Deliver a working example at each step.

## Four objectives for every delivery

Use the same revision, scene and settings to evaluate speed, visual
quality, scientific interpretation and reproducibility together. Keep
the four results visible separately. A faster drawing that changes the
answer fails. Include progress on these objectives in each incremental
source tag review.

| Increment | What a researcher can do | Evidence to keep |
| --- | --- | --- |
| 0a | Export a PNG safely and attach a producer figure without losing precision | Late reply, damaged destination and low-bit controls |
| 0b | Reopen a measured 181L baseline | Timings, source and camera identities, settings and decoded reference |
| 1–2 | Explore, style and compose a paper figure, including a quantitative overlay | Style gallery, blinded tasks, navigation profile and independent scientific verification |
| 3–4 | Inspect a portable cutaway in Blender and compare the result inside MolSysViewer | Geometry and clipping checks, matched CPU and GPU renders, memory and elapsed time |
| 5–6 | Follow a moving result, resume a film and preview without blocking exploration | Decoded samples, interactive latency and recovery from interruption |
| 7 | Choose a renderer from repeatable comparisons | Per-task cost, parity and named unsupported cases on each tested device |

### Commitments across phases

Keep these four activities running after the first demonstration. At each
source tag review, link the last accepted result, the candidate result and
the next experiment for each affected task. Mark missing evidence explicitly.
The numerical thresholds below are proposed engineering and design targets.
Revisit them with the first measurements and document any change.

**Protect interactive speed and memory.** Start with 181L in 0b. Add TcTIM,
the two trajectory scales and a measured million-atom stress test in that
order. Run a short correctness check on changes to drawing, picking or
capture. Repeat the [matched performance protocol](#speed-and-visual-quality)
at each renderer change and source tag. Track time to first useful pick,
rotation and seek p95, export latency, peak process-tree memory, retained
memory after 30 reopen cycles and VRAM where measurable. Keep the same
quality, visible atoms, overlays and hardware. Investigate a median cost
increase above 10% that exceeds baseline variation and repeats in a second
matched run. Profile the affected stage and record the cause or revert the
optimization before adopting a new baseline. Investigate sustained memory
growth even below that threshold. Never average away a scientific failure.

**Give MolSysViewer a recognizable first view.** Start the gallery in 0b
with the untouched opening view alongside a composed figure for each
[demonstration](#four-end-to-end-demonstrations). Direct the eye with a
quiet background, consistent depth cues and silhouettes, reserved highlight
colours and legible type. Keep quantitative scales and missing values
distinct from decoration. Freeze cameras, crops and display sizes, including
a narrow notebook and a full desktop. Compare the first load without Blender
or manual tuning, the proposed default and a publication style separately.
In phases 1–2, use blinded pairs and record preference and task accuracy
independently. Adopt a default only after legibility, scientific fidelity
and interaction cost have been checked. Preserve rejected examples and the
reason for the decision. Extend the gallery to motion and temporal stability
in phase 5.

**Compare with other tools regularly.** At the first baseline, each major
renderer change and at least quarterly during active development, review
standalone Mol*, PyMOL, ChimeraX and VMD against the same questions. Start
with time to inspect a known site, rotate a large structure, export a
readable figure and reproduce it from another process. Test each product's
defaults and a separate matched-quality recipe. Pin inputs, versions, device,
viewport, representation, camera, warm-up and output resolution. Alternate
run order. Record scripts, manual steps, variability, unavailable features
and licensing or access limits. Publish results per task only where the
work and quality are comparable. Turn the largest verified gap into an
experiment with a named scene and repeat the comparison after the change.

**Test Studio with scientists who do not program.** Start with a phase 0b
walkthrough and repeat with each new workflow. Ask five first-time users
to open 181L, expose the channel, identify Asp10 O, save a labelled figure
and reopen the same selection without code or coaching. Aim for four of
five completing the task in five minutes and zero silent changes of atom,
frame or pose. Record errors, time, help and abandonment per step. Check
keyboard navigation, focus, undo and recovery from a cancelled job. Add a
TcTIM comparison in phase 2, a device choice in phase 4 and a resumable
export in phase 5. Replay the corresponding Python recipe independently.
Fix the most frequent obstacle and repeat with new participants. Treat small
groups as design feedback and keep only anonymized results.

### Four end-to-end demonstrations

1. **181L.** Open the saved wall, expose both mouths, switch to a fill,
   pick Asp10 O and render an orbit. Reopen the figure and recover the
   same 53 lining atoms. Verify cut direction at a chosen video sample.
2. **TcTIM.** Recheck the [single-frame interface](../tests/test_tctim_figure_evidence.py)
   from the saved coordinates. Separately render the [controlled persistence case](../tests/test_interactions_scene.py)
   with original frames 4, 9, 18 and 25. Recover 50% uniform and 66.67%
   weighted presence, the contributing atoms and all four coverage states.
   Label the synthetic observations explicitly.
3. **3PTB.** Inspect the five stored poses with BindingMT. Compare the
   visible contacts before and after filtering. Preserve the underlying
   inventory and the distinction between a row and a pose with geometry.
   Reopen a labelled comparison with its pose, frame and filter intact.
4. **Large trajectory.** Seek, select and play while updating a quantitative
   overlay. Export a short sequence, resume after interruption and verify
   every sampled frame. Pair the tiled scale control with a separately
   sourced trajectory with real time and known observations.

For each case measure opening, interaction and export, review the result
at final size and repeat the scientific check from the published files
in a clean process. Keep the recipe, runnable Python, required versions,
inputs, selections, producer results and checksums together. Explicitly
distinguish a verified historical observation from a recalculated result.

## One scientific scene

MolSysViewer owns the [scene](scene_contracts.md), [session](session_reproducibility.md),
[figure specification](../molsysviewer/figures.py) and [Movie timeline](movie_timeline_design.md).
Scientific providers own their results. Freeze a versioned description
from a confirmed draw or an explicit evaluated Movie sample. A headless
job must resolve its camera and geometry before accepting that description.
Never recalculate a pocket, complete a missing observation or change
trajectory membership in a renderer.

| Record | Information to preserve |
| --- | --- |
| Source and time | Source identifiers and digests, local and original structure indices, scene revision, exact sample time and observation row |
| Objects | Stable typed identities, owners, tags, atom and group maps, layers, visibility, coordinates with units, topology, geometry and instances |
| Composition | Projection, camera, target, up, field of view or orthographic scale, aspect, framing, structural and local clips with retained sides |
| Appearance | Resolved colours and colour space, opacity, materials, lights, scalar ranges, background and alpha convention |
| Overlays | World anchors, text, legends, plots, screen layout and [producer observations](figure_observation_contract.md) |
| Output | Requested and actual renderer, version, device, sampling, colour transform, dimensions, conversions, omissions and hashes |

Use `RenderSpec` as a working name for a versioned rendering recipe alongside
`FigureSpec`. Keep reusable intent separate from per-run observations.
Round-trip both through a fresh reader. Preserve old defaults, reject
unknown required features and test a newer optional field. Keep the
[figure bundle](../molsysviewer/_private/figure_bundle.py) checks for decoded
pixels and sibling MSV bytes. Record final file hashes in a separate manifest
to avoid self-reference. Preserve actual inputs alongside their digests.

Resolve capabilities before dispatch. Identify unsupported objects and
effects by name and require explicit consent to approximate or omit them.
Frozen exports preserve their input even as the user keeps working.
A preview follows the newest revision. Live Movie cancellation leaves
the last applied pose as specified in the [Movie contract](movie_timeline_design.md).
An isolated Blender job never moves the live playhead or restores an older
camera over a more recent user edit.

## 0. Reliable exports and baseline measurements

**0a implemented.** [MolSysViewer #398](archive/late_python_png_reply.md)
uses the [request registry](../molsysviewer/viewer/frontend_requests.py)
to match the view, endpoint, request and revision. Each live export
validates the PNG stream and scaled dimensions before replacing a file.
A timeout retires the request and reports failure. The headless route
remains available when no live frontend is ready. A real Qt WebEngine
test also exposed a queued camera reset. The renderer now commits an
explicit camera before taking the image. The guard observes both native
camera positions, delays a real PNG and compares decoded output.

In Jupyter, the experimental `await view.export.image_async(...)` keeps
the kernel available for replies. The [live widget test](../tests/_jupyter_png.mjs)
checks a stopped frame, cancellation, stale delivery and a successful
retry. File validation and publication are still synchronous. The
five-second default bounds capture and waiting for ownership.

[MolSysViewer #399](archive/producer_png_precision.md) preserves the
producer's encoded image samples. The new version 2 receipt covers the
complete 16-bit PNG except for the evidence entry. Version 1 remains
readable. The [low-bit guard](../tests/test_figure_bundle_precision.py)
checks samples independently and rejects substitution.

**0b started.** The [181L control](performance/rendering_181l_20261215.md)
checks the recovered cut, a complete orbit, a real wall pick, ordinary
PNG pixels and session recovery in a second Python process. The reference
keeps the original camera and includes the limitations visible in that view.

**0b remaining work**

1. Match the applied structure, frame and pose to the requested scene.
   Test camera changes during export, including a cancelled request followed
   by a user edit. A revision key alone cannot identify an applied pose.
2. Give long jobs progress, bounded waiting, cancellation and one terminal
   result. Avoid blocking the Jupyter dispatcher. Coordinate access to a
   shared image pass with Studio and Movie until GPU work actually settles.
   Decode and validate a temporary output before atomic publication. On
   failure preserve the previous file, release resources and allow retry.
3. Extend the [benchmark scenes](#benchmark-scenes) and collect the
   [performance baseline](#speed-and-visual-quality) before optimizing.
   Capture idle, navigating and rendering states. Include process memory,
   physical presentation and the time to a visible selection highlight.

**Exit.** Demonstrate a delayed real reply, an invalid PNG, endpoint
closure, concurrent independent views and successful recovery. Publish
one verifiable ordinary figure with measured timings and a replay recipe.
The isolated Qt receiver probe alone cannot close this phase.

## 1. Progressive lighting for still images

Extend [PNG and figure export](../molsysviewer/exports.py) and the
[image renderer](../molsysviewer/js/src/managers/viewport-image-renderer.ts)
with the same explicit choice in Python and Studio. Keep ordinary PNG
defaults. Offer screen-space global illumination (SSGI) with bounded
iterations, denoising, progress and cancellation. Keep output scaling,
multisampling and illumination separate. Mol* 5.13.1 interprets
`maxIterations` as an exponent. Record actual iterations and path.

1. Turn the [181L experiment](render_quality_vision.md#feasibility-check-on-181l)
   into a browser check using the [verified wall and fills](development_data.md#december-11-surface-and-comparison-replay).
   Wait for the requested draw and [image assets](../molsysviewer/js/src/plugin/image-assets.ts).
   Check the source frame and camera before and after each capture.
2. Capture ordinary, four SSGI iterations, then ordinary again at 320 × 240.
   In the installed Mol* helper, reading `imagePass` again can reapply
   illumination settings from the canvas. Inspect the pass at the actual
   draw on both ordinary and cancellable routes. Require exact restoration
   on the pinned deterministic setup. A pixel change alone proves neither
   the lighting path nor an improvement.
3. Repeat at 2400 × 1800 on a physical GPU with light, dark and transparent
   backgrounds. Inspect edge halos, text, scalar colours and cavity depth.
   Exercise unsupported hardware, excessive dimensions, timeout, cancellation
   and another export in the same view. Report any unavailable requested mode.

**Exit.** Python and Studio reproduce the selected path. Ordinary captures
survive each outcome. Retain side-by-side images and a human assessment at
publication size.

## 2. Reusable publication and illustration styles

Make the first view readable with Mol* alone. Build a reference gallery
of the following proposed visual directions on identical inputs. Keep only
distinct, usable presets after review. Names remain provisional.

| Direction | Visual purpose |
| --- | --- |
| Scientific | A clear default with legible selections and calibrated colours |
| Publication | Consistent line weights, labels and print contrast |
| Illustrative | Flat colours, hierarchy and clean molecular silhouettes |
| Cinematic | Stable lighting and materials across camera motion |
| Minimal | Simplified diagrams with explicit omissions |
| Technical | Measurements, contacts, directional glyphs and quantitative legends |
| Studio | Large labels and high contrast for talks and demonstrations |
| Cover | Deliberate lighting, materials and negative space for editorial artwork |

Offer reversible framing and label placement suggestions. Preserve a
user's camera and scientific focus unless they accept the change. Compare
the first loaded scene and the final figure on light and dark backgrounds,
in greyscale and with colour-vision simulations. Check typography, occlusion,
contrast and task accuracy alongside aesthetic preference.

Keep [appearance separate from structural recipes](scene_look_styles_direction.md).
Offer a clear publication style, a flat Goodsell-inspired illustration
and a cinematic lighting study on the same structure. Build reusable
materials for cartoons, ligands, translucent pockets and surfaces. Compare
silhouettes, ambient occlusion, shadows, antialiasing, roughness and
sharpening. Keep scientific scalar palettes distinguishable. Make effects
that obscure measurements, such as depth of field, opt-in.

Compose an overview, pocket detail and plot in one figure. Support aligned
comparison panes, linked or independent cameras, common scalar limits,
panel letters, legends, collision-aware labels and scale bars with declared
units. Use a defined depth for a perspective scale or suppress it. Preserve
each panel's source, camera, observation row and crop. Check synchronized
samples before composing. Keep controls out of exported artwork.

Round-trip settings through a session, **Copy Python** and batch variants.
Separate physical size at 300 or 600 dpi, final pixels, supersampling and
downsampling. Verify actual file dimensions and print metadata. Start the
[professional output checks](#professional-outputs) here and qualify the
high-precision passes with Cycles in phase 4.

**Exit.** Reopen the [TcTIM interface figure](../tests/test_tctim_figure_evidence.py)
in a clean interpreter. Recover the same observations, cameras, annotations
and styles. Rebuild a multi-panel layout and verify its scales, crops and
row mappings. Review 181L and TcTIM at final size. Changing style must leave
atom membership, measured values and frame identities unchanged.

### Scientific visualization across phases

Start with stored results and linked views. In phase 2 compare an ensemble
and show uncertainty, coverage and a second property simultaneously using
independent channels such as colour and glyph length. Give each quantity
its own units, limits and legend. A missing value must remain distinguishable
from zero, an excluded sample and an unevaluated frame.

For phases 3–4 prototype scalar fields, vector glyphs, electron density
and electrostatic potential from verified provider data. Test grid origin,
axis order, spacing, units, isovalue, signs and registration against known
landmarks. In phases 5–6 follow changing surfaces, cavity membership,
contacts and networks through reordered frames. Mark gaps and unavailable
correspondence. Validate against the provider at selected times and after
reopening. Keep calculation, preparation and domain interpretation with
the [scientific owner](core_and_addon_boundary.md). Record unsupported
provider cases separately from verified rendering.

## 3. Editable Blender scene

Write a portable, versioned package and a reviewed importer for one frozen
frame. Separate typed object metadata from hashed geometry and assets.
Reject missing, stale or incompatible inputs before constructing the scene.
Compare native Mol* GLB plus explicit mapping with direct geometry transfer.
Evaluate [MolecularNodes](https://bradyajohnston.github.io/MolecularNodes/)
for editable molecular representations while retaining provider surfaces
and overlays. Record what remains editable and what requires baking.

Build named collections, materials and cameras. Verify Å conversion under
a non-default unit policy, origin shifts, handedness with a chiral landmark,
assembly instances, normals, orthographic and perspective projection.
Preserve opacity, independent mouth planes and structural sections. Use
editable cuts or retain the original geometry to regenerate baked cuts.
Exclude manipulation handles. Declare geometric labels and composited
overlays separately. Package assets for a self-contained `.blend`.

**Exit.** Produce the portable package without Blender. Import it elsewhere
and open the resulting project in a fresh Blender process without the
source checkout. Verify the camera, 53 lining atom identities, both mouth
planes, Asp10 O and the retained side. Invert the cut while the mouths
stay fixed. Keep the byte-identical clipped and unclipped native GLBs
from the feasibility check as a negative control for relying on meshes alone.

## 4. Still images with Blender Cycles

Run [Cycles](https://www.cycles-renderer.org/features/) in an isolated
local Blender process. Start with a CPU reference and add explicit GPU
selection. Offer draft, publication and final profiles with resolved sample
counts, seed, denoising, lighting, transparent film and colour management.
Compare a controlled light rig with an HDR environment map (HDRI) with
recorded licence and hash. Support a cropped test render before rendering
a full frame. Compare the same region using a fixed seed and a declared
tolerance for sampling and denoising differences.

Return the completed still directly to Studio and the notebook. Let the
user compare it with the matching Mol* image, zoom to a shared region,
inspect the settings, save or repeat. Keep a prior result labelled with
its revision when the live scene changes. Record which device performed
the render. A missing executable, incompatible version, unavailable device,
worker crash and invalid output need distinct diagnostics and recovery.

**Exit.** Render 181L and TcTIM from a live scene and a reopened session
on CPU and a physical GPU. Compare anchors, silhouettes, colour scales,
alpha and overlays. Inspect the result inside MolSysViewer and reopen
the saved figure independently. Test the [output matrix](#professional-outputs),
interrupt the worker during rendering, preserve the existing file and
complete a subsequent export.

## 5. Animations and video through Movie

Separate frame production from [sampling](../molsysviewer/viewer/_movie_sampling.py),
composition, encoding and [publication](../molsysviewer/viewer/_movie_export.py).
The existing live route checks primary-canvas capture v2 and describes
Mol* multisampling in its manifest. Preserve those checks on that route.
Give Blender its own capability check and accurate manifest. Share the
[Movie evaluator](../molsysviewer/viewer/movie.py), exact sample times and
existing MP4 and WebM encoders. Leave offline HTML playback independent.

Drive camera, structure, visibility, materials, lighting and annotations
from each evaluated sample. Cache topology independently from coordinates,
instance transforms and appearance. Invalidate the affected data on every
change. Bound queued frames and stream an ordered PNG sequence with a
manifest. Add opt-in [resumable jobs](#batch-jobs-and-resource-limits).
Test an interrupted render and a changed asset before resuming.

**Exit.** For the [three-second lysozyme and HED control](../tests/_movie_story.py)
at 2 fps verify 0, 500, 1000, 1500, 2000 and 2500 ms and structures
`0, 0, 0, 1, 2, 0`. Preserve evaluated absence at 1500 ms and an unevaluated
interaction at 2000 ms in these synthetic controls. Check every label and
plot against its source frame. Decode the video and verify order, duration
and overlays. Compare resumed and uninterrupted sequences. Repeat at
24 fps with 72 frames to review flicker, denoising and motion. Exercise
reverse seeks, cancellation, encoder failure and the original route with
Blender absent. Motion blur must never invent intermediate scientific states.

## 6. Interactive Blender preview in Jupyter and Qt

Extend the phase 4 comparison into a linked preview. During rotation,
picking or scrubbing, keep Mol* interactive. After a short measured pause,
send a low-resolution request and progressively refine the latest result.
Show the frame, progress and a cancel action. Allow a user to pin a prior
result for comparison or promote a preview's recipe to a full render.

Keep at most one active and the newest pending request per preview,
subject to the shared resource budget. Match view, endpoint generation,
scene, camera, quality and sample time. Reject older refinements even at
the same pose. Compare process startup against a warm worker with an idle
expiry. Invalidate old work on disconnect and verify identity on reconnect.

**Exit.** In a real Jupyter kernel, rotate 181L, change its cut, scrub
Movie forwards and backwards, then deliver an older result last. Close
and reopen a popup, stop the worker, reconnect and recover the session.
Check independent views and a second comparison pane. Repeat 30 open and
close cycles on one kernel with [live capture controls](../tests/test_jupyter_live_capture.py).
Measure first and refined image latency, retained views, memory after
cleanup and orphan processes. Verify the same interaction in a visible
Qt window before claiming Qt support.

## 7. WebGPU and native GPU rendering

Build an isolated WebGPU prototype with an explicitly identified Mol*
provider or a separate test renderer. Keep the locked WebGL build as the
control. Check actual adapter capabilities in Chromium, Jupyter and visible
Qt. A browser exposing `navigator.gpu` alone cannot establish support.
Review any Mol* upgrade independently.

Render and pick 181L. Compare depth, transparency, clipping and progressive
lighting with phase 1. Exercise coordinate updates and buffer reuse at
104,856 and 314,568 atoms. Compare rasterization, screen-space lighting and
full-scene ray tracing as distinct methods. Measure an isolated native
offscreen candidate such as OSPRay or an OptiX-based renderer against CPU
and GPU Cycles on a common still before proposing another dependency.

**Exit.** Match camera, picks, frame indices, clipping and overlay anchors
on physical hardware. Exercise missing adapters, device loss and recovery
through an explicitly reported WebGL path. Compare cost at equal quality
and quality at equal time. Recommend a renderer per use case with measured
benefit and scientific parity. Retaining WebGL is a valid outcome.
Missing hardware leaves the corresponding comparison open.

## Professional outputs

| Target | First path | Independent check |
| --- | --- | --- |
| PNG and transparent PNG | Mol* and Cycles | Decode size, colour, straight or premultiplied alpha and edges over two backgrounds |
| 16-bit PNG and TIFF | High-precision source in phase 4 | Read actual bit depth, dynamic range, colour profile, resolution and a precision ramp |
| Multilayer OpenEXR | Cycles in phase 4 | Read linear colour, depth with units, normals with coordinate basis, shadow, masks and stable object IDs |
| SVG and PDF | Figure composition in phase 2 | Reopen vector labels, leaders, legends and plots over the declared raster molecular layer at print scale |

Keep a mapping from object IDs to the frozen scene. Recompose layers and
verify landmarks and masks with a second reader. Report quantization,
colour transforms, alpha handling, fonts and any rasterized overlays.
Do not advertise extra precision by promoting an 8-bit PNG. An unsupported
pass needs an explicit capability result.

## Batch jobs and resource limits

Start locally with headless Python. Run a figure series, selected frames
and Movie overnight from the same recipes as Studio. Estimate pixels,
geometry, working buffers, output space and queue depth before dispatch.
Limit concurrent workers, CPU threads, GPU allocation, RAM, VRAM and disk.
Measure peaks where observable. Expose unknown limits and reject or
request smaller work when the budget is insufficient. Give interactive
work priority and surface progress, cancellation and per-item failures.

Use a bounded, opt-in checkpoint directory. Bind each completed frame to
the input, timeline, sample, settings, assets, engine and frame digests.
Resume only verified matches. Test corruption, disk exhaustion, process
loss and interruption during final publication. Retain only explicitly
requested checkpoints with a cleanup policy. Release all owned workers,
temporary files and GPU resources. A future remote worker requires a
separate review under the [remote plan](remote_rendering_plan.md). Keep
the first design local and never transfer scene data implicitly.

## Benchmark scenes

| Input | Test that must remain true |
| --- | --- |
| Dialanine | Distinguish two requests at equal resolution and verify camera, alpha and recovery |
| Pentalanine | Reorder and repeat nonconsecutive structures, preserving observations, distances and missing torsions |
| [181L wall and fills](development_data.md#december-11-surface-and-comparison-replay) | Match cut direction, two mouths, lining membership, transparency, labels and picking |
| TcTIM interface and TIM comparison | Preserve measured values, corresponding residues, legends and independent sources in aligned panes |
| [BindingMT 3PTB](development_data.md#december-11-embedded-host-checks) | Verify the provider's original fixture and five rows, `pose_1` at position 4 and frame 0, and stored versus filtered contacts without inventing geometry |
| Lysozyme and HED | Preserve sampled state, time and overlays through encoding and recovery |
| [Tiled HP35](performance/trajectory_scale_20261211.md) | Check 104,856 and 314,568 atoms, repeated and random seeks, coordinates, memory and disposal. The synthetic displacement is a scale control |

Record verified source hashes, camera, settings, expected
identities and a named failure case. Use the [shared inputs](development_data.md)
and provider manifests. Keep the 3PTB host check separate from a standalone
installation. Add a million-atom stress case after the two smaller scales
fit measured budgets. Record the largest completed case and the first
limiting resource even when a target is missed.

## Speed and visual quality

Measure from phase 0 on a named physical GPU at 1920 × 1080, device pixel
ratio 1, with fixed camera paths, styles and quality. Freeze hardware,
driver, software revisions and power profile before comparing. Use at
least three independent launches and 100 steady-state samples per launch
for interactive p95 estimates. Separate cold startup, warm reuse, input
decode, upload, command processing, completed draw, encoding and file I/O.
Measure software rendering separately. Preserve raw timings and failures.

**Proposed engineering targets for evaluation.** These are unmeasured
goals, subject to review after the baseline. They carry no release claim.

| Workload | Target on the reference machine |
| --- | --- |
| Rotate 181L or TcTIM after load | p95 frame interval ≤ 16.7 ms, pick to visible highlight ≤ 50 ms at p95 |
| Rotate 104,856 atoms with fixed representation | p95 frame interval ≤ 33.3 ms, cached structure change to confirmed draw ≤ 100 ms at p95 |
| Warm Blender preview of 181L | First 640 × 360 draft within 1 s at p95 after camera settles. Keep Mol* navigation within 10% of its baseline p95 |
| Repeat captures and reopen | Zero misassigned frames, orphan workers or unreleased jobs over 30 cycles. Investigate growing retained memory after warm-up |

Stretch targets are a p95 interval of 8.33 ms for small and medium scenes
on a 120 Hz display and 16.7 ms at 104,856 atoms. Pin the representation
and record actual presentation and dropped frames. Measure file open to
first successful pick, including I/O. Profile sequential playback and
random seeks with bounded prefetch, direction reversal and eviction.
Keep the original frame and topology maps across cache hits.

After phase 0b, set per-scene CPU, RAM and VRAM budgets from the baseline.
Compare each candidate against the last accepted measurements on the same
host. Flag reproducible regressions outside the measured run-to-run variation
before accepting a faster path. Scale beyond one million atoms in measured
steps only while memory, interactivity and scientific checks remain within
budget. Record the limit and cause of each stopped run.

Run performance work alongside feature delivery. In phase 0 profile time
spent preparing geometry, moving bytes and waiting on the GPU. In phases
1–2 optimize the largest measured cost on the current WebGL path. Test
incremental coordinate uploads, reuse of unchanged geometry, culling,
instancing and adaptive detail during gestures. In phases 4–6 measure
contention with active renders and tune the queue to preserve interaction.
Restore full detail before a final pick or export.
Reject faster results that drop atoms, hide overlays, skip requested samples
or return before the [confirmed draw](performance/trajectory_scale_20261211.md#first-draw-and-navigation).
Report median and p95, long tasks, peak resident memory, VRAM when available,
time to first usable frame, time to final quality and throughput.

Review blinded pairs at final size on light, dark and transparent backgrounds.
Ask reviewers to find Asp10 O and both openings in 181L, read the TcTIM
contact legend and follow HED in Movie. Record errors, time, preference,
colour accessibility, label collisions and temporal artifacts separately.
Use the [cross-tool review](#commitments-across-phases) to identify
specific improvements worth testing.

## Acceptance and handoff

Record results per host and phase as passed, failed, unavailable or untested.
A simulated response, software renderer or offscreen window only qualifies
the path actually exercised.

| Surface | Required demonstration for a support claim |
| --- | --- |
| Headless Python | Intentional Mol* fallback, portable export without Blender, explicit Cycles worker and resumable batch with Blender |
| Live Python and Studio | Same recipe, correct canvas and destination, progress, cancellation and saved result |
| Jupyter, detached Studio and popup | Independent request routing, disconnect, reopen, preview and memory checks in a real kernel |
| Comparison | Correct pane identity, paired timestamps, separate cameras and shared scales |
| Visible Qt with a physical GPU | Gestures, picking, responsiveness during rendering, preview, device identity and cleanup |
| Offline HTML and saved artifacts | Existing playback, figures and metadata remain readable without launching Blender or a render worker |

**Final walkthrough.** Reopen the 181L wall, cut the protein, compare Mol*
and Cycles inside MolSysViewer and inspect the editable file. Animate a
camera move in Movie. Pause the notebook preview and match that sample
against the decoded video. Pick Asp10 O in WebGL and WebGPU and verify the
same source atom. Keep the moving ligand test separate.

**Scientific review.** Require exact identity, membership, visibility and
sample time. Start with a one-pixel tolerance for projected geometric
anchors at the same resolution. Document any justified change before
comparing engines. Review text and colours separately from geometry.

**Integration review.** Follow the [optional engine rules](../MOLSYSSUITE_GUIDE.md#optional-engines-and-external-methods)
and [dependency inventory](dependency_contract.md). Check and run the same
executable. Qualify one installation without Blender and another that must
execute it. Keep worker scripts under project control. Accept data only
from scene packages. Never run embedded scripts or let a saved session
choose an executable.

**Delivery review.** MolSysViewer owns each phase. Start on Linux with
Python 3.14. Retain the runnable test, Python example, relevant Studio or
notebook workflow, host matrix, before/after images, commands, revisions,
device information, input and output hashes and known limits. Apply the
[shared data policy](development_data.md). Remove disposable files and
workers. Review remaining gaps before advertising support.

## Start here

1. Keep the [measured 181L cut](performance/rendering_181l_20261215.md)
   as the control. Add an independently named figure with both openings
   in frame, a legible Asp10 O label and a deliberate choice about showing
   the section disc. Check that a requested scientific legend reaches the
   PNG without navigation buttons or edit handles. Preserve the original
   camera and the OpenCASTp observation in the reference.
2. Exercise pending structure changes, camera edits and long-running jobs
   in a real Jupyter kernel. Recheck [Python requests](../tests/test_image_export_request.py)
   and the [Studio PNG workflow](../molsysviewer/js/tests/e2e/studio-image-export.e2e.ts)
   alongside the independent Movie export controls.
3. Extend the [181L browser replay](../molsysviewer/js/tests/e2e/surface-replay.probe.ts)
   with phase 1 lighting. Review the images and measured costs before
   choosing public option names or changing any defaults.
