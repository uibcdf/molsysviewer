# MolSysViewer rendering work plan before 1.0

**Approved scope, December 15, 2026.** The automated phase 0 review is complete. All seven
feature phases remain in scope. Explore a molecule at interactive speed,
turn a discovery into a figure or film without leaving MolSysViewer, and
let a colleague reopen the exact scientific state behind it. Speed, visual
quality, scientific accuracy and reproducibility each need their own evidence.

**[Phase 5 has verified animated lighting in the prepared 24 fps Cycles Movie](#delivery-order).** New to the project?
Follow the [first-day exercise and 181L replay](rendering_first_task.md).
For the next sequence of contributions, [start here](#start-here).
Keep the default renderer, dependency list, release gates and tag schedule
unchanged. Follow the [scope expansion plan](pre_1_0_expansion_work_plan.md)
and the [candidate checklist](checkpoints.md#candidate-acceptance-checklist).
Track [Movie #34](https://git.uibcdf.org/MolI/molsysviewer/issues/34),
[moving capture #35](https://git.uibcdf.org/MolI/molsysviewer/issues/35) and
[Mol* #39](https://git.uibcdf.org/MolI/molsysviewer/issues/39) separately.

## What the scientist sees

Explore the 181L cavity, position the cut and frame the scene in the
interactive Mol* canvas. When the composition is ready, ask Studio
to render that frozen scene with Cycles in the background. Compare the
completed image with the live Mol* view at the same framing. Save the
figure, send the composition to Movie or open an editable copy in
Blender. Every control should have a Python equivalent.

**Blender is an optional external application.** Keep the rendering controls,
job handling, scene export and a small Blender adapter in MolSysViewer,
following the [visualization boundary](core_and_addon_boundary.md).
Ship the adapter with MolSysViewer so users need no separate scientific
add-on or Blender plug-in. Launch the selected Blender executable in the
background with a project-owned script. Keep Blender's Python environment
inside that process. Evaluate MolecularNodes separately for richer editing.

| User choice | Where it runs | What comes back |
| --- | --- | --- |
| Explore, pick and make a Mol* figure | Existing interactive or headless Mol* route | Immediate navigation and PNG with optional progressive lighting in Python |
| Hand off a scene | MolSysViewer writes portable data without Blender | A versioned package for a machine with Blender and the reviewed importer |
| Edit in Blender | Blender imports the package and saves the project | A self-contained `.blend` file for further work in Blender |
| Render with Cycles | Local Blender worker on a selected CPU or GPU | A still inside MolSysViewer in phase 4, an image sequence or video in phase 5 |
| Request a linked draft preview | Mol* handles gestures and picks while Blender refines a settled view on the requested preview route | A phase 6 draft that identifies its frame and any pending changes |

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

The [live structural Blender workflow](development_data.md#december-22-live-structural-blender-preparation)
covers phases 3–5 in the primary Jupyter canvas. Studio builds an editable
project, renders the still and saves it with the MSV and receipt. Python
prepares editable Blender projects from acknowledged Movie samples with
exact time, frame, camera and geometry. Python now renders those
projects to H.264 on CPU and resumes by reusing verified films.
The Movie panel exposes the same prepared structural profile. The
supported scientific overlay is a single-atom callout. Its anchor follows
the current structure and its visibility follows the authored Movie.
The prepared scientific Movie profile carries its own broader overlays
and lighting mapping.
[Studio Movie and callout evidence](development_data.md#december-22-studio-structural-cycles-movie-and-atom-callouts)

Update the relevant row in place with the tested
revision, evidence and next open check. Both 181L views have separate
software and GPU measurements.

| Work | Depends on | State and next evidence |
| --- | --- | --- |
| [0a · request identity and precision](#0-reliable-exports-and-baseline-measurements) | Existing export paths | **Implemented** in `db3f0f02`. Keep late-reply and 16-bit controls. |
| 0b · ordinary 181L | 0a | **Verified** on [SwiftShader and headless EGL](development_data.md#december-15-rendering-baseline). GPU draw p95 [missed the proposed target](performance/rendering_181l_20261215.md#results). |
| 0b · [publication view](rendering_first_task.md#implementation-steps) | Verified 181L | **Implemented** in `0aba2098`. [Independent recovery and cost](performance/181l_publication_20261215.md). Human reading of the openings and projected Asp10 O remains open. |
| 0b · [capture and recovery](#remaining-0b-work) | 0a | **Source checks implemented.** `17987d24` covers [one kernel and shared capture](performance/181l_interaction_20261215.md#live-jupyter-capture). `ff4a0d83` and `e57b332f` check [applied edits and isolation](performance/181l_interaction_20261215.md#studio-and-movie). [Studio and Movie](performance/181l_interaction_20261215.md#software-checks-on-eight-cpus) passed on eight CPUs after exceeding deadlines on four. |
| 0b · [measurements and review](#remaining-0b-work) | Ordinary 181L, then the new view | **Automated review complete.** [181L interaction, retention and first gallery](performance/181l_interaction_20261215.md) exposed a tooltip retained on reused hosts, addressed in `88b918e6`. The [TcTIM comparison](performance/181l_interaction_20261215.md#tctim-interface) and [two HP35 orbits](performance/trajectory_scale_20261211.md#physical-gpu-follow-up-on-december-15) are measured. [Repeated seeks](performance/hp35_state_updates_20261215.md) met 100 ms at 104,856 atoms. [Studio load and selection](performance/hp35_studio_20261216.md) improved at 104,856 atoms. Load time also fell at 314,568. [Canvas resize](performance/hp35_resize_20261216.md) now covers interrupted slides. The [water line experiment](performance/water_lines_20261216.md) remains isolated. The [TcTIM replay](performance/tctim_cadence_20261216.md) covers GPU time and reuse. [Shared programs](performance/shared_programs_20261216.md) skip unused variants after animation. [Asynchronous activation](performance/hp35_async_20261216.md) preserves interrupted effects. Both compilation pilots delayed other work. [MSV to first wall hit](performance/181l_open_20261216.md) covers both 181L cameras. [Startup measurements](performance/181l_startup_20261216.md) support a provider proposal in MolSysMT. The [first applied draw](performance/181l_draw_20261216.md) retains the current loop. The [cylinder depth pilot](performance/181l_depth_20261217.md) delayed an opacity change. [Both 181L orbits](performance/181l_orbit_20261217.md) missed 16.7 ms. The [single-plane pilot](performance/181l_clip_20261217.md) improved cold picking and delayed a shape change. [Moving sections](performance/181l_sections_20261217.md) retained both cameras. Shared ray intervals reduced the cold EGL wait for two planes. [Cylinder interiors and camera limits](performance/181l_interior_20261217.md) improved cold first use and corrected two clipping failures. [Section motion](performance/181l_section_motion_20261217.md) now reuses editing discs. [Input timing](performance/181l_clip_cost_20261217.md) improved during drag. [Independent CPU samples](performance/181l_waits_20261217.md) separate the initial second-plane waits from later pauses. Human trials and the visible Vulkan readback remain open. The [Nauta Qt check](performance/181l_nauta_desktop_20261221.md#linked-cycles-in-installed-qt) passed on 181L. |
| [1 · progressive lighting](#1-progressive-lighting-for-still-images) | 0 | **Automated comparisons complete.** [Python](performance/181l_illumination_api_20261217.md) and [Studio](performance/studio_illumination_20261218.md) preserve ordinary defaults. The [181L print comparison](performance/181l_print_20261218.md) covers three backgrounds. [TcTIM](performance/tctim_scalar_20261218.md) covers measured scalar colours in `1e35f113`. Human print review remains open. |
| [2 · styles and panels](#2-reusable-publication-and-illustration-styles) | 1 | **Python and Studio composition verified.** The [publication recipe](performance/publication_api_20261221.md#181l-anchors-and-tctim-at-178-mm) checks paper, layout and annotations on 181L and TcTIM. TcTIM retains its plot text in SVG and PDF. The [HP35 lighting comparison](development_data.md#december-21-hp35-cycles-lighting-comparison) measures edge contrast on white and navy with the same geometry. Human print review and the public preset decision remain open. |
| [3 · editable Blender scene](#3-editable-blender-scene) | 0 and frozen 181L | **181L and prepared pentalanine verified.** The [editable 181L project](performance/181l_blender_project_20261220.md) reopens with the original camera and 53 lining atoms. The [pentalanine recipe](performance/publication_pilot_20261221.md#pentalanine-scene-reuse) reorders saved conformers with the same editable atoms, signed measurements and renders per source model. Wider assembly remains exploratory. |
| [4 · Cycles stills](#4-still-images-with-blender-cycles) | 2, 3 | **Three prepared scientific scenes.** The [181L check](performance/181l_jupyter_cycles_20261220.md) and [measured TcTIM transfer](performance/tctim_blender_20261220.md) cover CPU and OptiX in Jupyter. The [pentalanine comparison](performance/native_molstar_and_approved_figures_20261221.md#pentalanine-stills) verifies editable geometry, materials and signed measurements across three conformers. The [approved figure](performance/native_molstar_and_approved_figures_20261221.md#approved-181l-figure) reproduces the film and figure layer at 1600 × 1200. The [Nauta Qt check](performance/181l_nauta_desktop_20261221.md#linked-cycles-in-installed-qt) passed with the prepared 181L project. Arbitrary transfer remains open. |
| [5 · Movie](#5-animations-and-video-through-movie) | 4 and Movie evaluator | **Camera, lighting and saved section tracks verified.** [181L](performance/181l_section_movie_20261221.md) follows the same saved cut in Mol* and prepared Cycles, with atom-anchored callouts and byte-identical resumption. [TcTIM](performance/tctim_blender_20261220.md#two-independent-sections-in-a-saved-movie) verifies independent cuts with opposing retained sides and preserves 68 scalar sites. Native Jupyter receives the [2 fps](performance/hed_cycles_movie_20261220.md#studio-and-python) and [24 fps](performance/hed_cycles_motion_20261220.md#studio-and-python-at-24-fps) HED movies. The [animated light control](performance/hed_cycles_lighting_20261220.md) covers all 72 samples. [Section orientation](performance/181l_section_movie_20261221.md#rotation-and-translation-in-the-same-movie) now agrees across Mol* and Cycles in 181L and TcTIM. [The saved pentalanine Movie](performance/publication_pilot_20261221.md#a-saved-movie-of-the-three-conformers) verifies three measured conformers across 72 decoded samples, including the scientific captions. |
| [6 · interactive preview](#6-interactive-blender-preview-in-jupyter-and-qt) | 4 and sample identity from 5 | **Linked stills verified in Jupyter and in the installed visible Qt dock.** The [Movie checks](performance/hed_cycles_preview_and_webgpu_20261220.md#linked-preview-in-jupyter) cover reopening and 30 closes. The [Qt comparison](performance/rendering_followup_20261221.md#installed-native-qt-dock) checks physical WebGL2, a native pick, approval under movement and worker cancellation. The [visible Qt check](performance/181l_nauta_desktop_20261221.md#linked-cycles-in-installed-qt) passed on Nauta. |
| [7 · GPU comparison](#7-webgpu-and-native-gpu-rendering) | 1, 2, 4 and timing from 5 | **Local 181L compatibility and offscreen recovery verified.** The [provider experiment](performance/publication_pilot_20261221.md#mol-webgpu-compatibility) restores the clipped image and scientific pick. The [surface study](performance/publication_api_20261221.md#mol-surface-extraction) compares both default extraction and a matched CPU mesh. The [official snapshot](performance/publication_api_20261221.md#maintained-provider-check) still fails the compatibility pick. The [Nauta browser trials](performance/181l_nauta_desktop_20261221.md#visible-mol-vulkan-presentation) verified automatic recovery on the GTX 1080 and exposed transparent viewport readbacks. The [Ixtlilton Vulkan trial](development_data.md#december-21-visible-vulkan-on-ixtlilton) passed physical presentation and automatic recovery. A maintained compatibility fix remains open. |

### Decisions and experiments

The approved scope covers all seven feature phases. Record the result of
each experiment in the owning phase before adopting a public option,
default or dependency.

| Design decision | Open question | How to decide |
| --- | --- | --- |
| Keep interactive Mol* navigation and picking. Preserve the ordinary capture. | Which lighting and styles should we offer or enable initially? | Compare the ordinary image with opt-in variants using the [four objectives](#four-objectives-for-every-delivery). |
| Scientific providers own their observations. Freeze the scene and recipe for export. | Which fields belong in a reusable recipe and which in a run record? | Round-trip [one scene](#one-scientific-scene) through two readers. `RenderSpec` remains a working name. |
| Integrate Blender as an optional external process with an adapter owned by MolSysViewer. | Use mapped GLB, direct geometry or optional MolecularNodes for particular objects? | Test editable cuts, identities, materials and missing dependencies in phase 3. Retain the [GLB counterexample](render_quality_vision.md#feasibility-check-on-181l). |
| Bound jobs and preserve the user's latest edits. | Start one process per render or reuse a warm worker? | Compare cold start, steady latency, memory after 30 cycles and cleanup on cancellation in phases 4–6. |
| Keep WebGL as the control. | Does another GPU path justify maintenance or a dependency? | Require matched scientific results, supported hardware, recovery and measured benefit in phase 7. |

The [numerical targets](#speed-and-visual-quality) are proposals. Record a
miss and investigate it. Keep support claims scoped to the
[tested hosts](#acceptance-and-handoff).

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

**0b automated review complete on the tested hosts.** The [181L control](performance/rendering_181l_20261215.md)
checks the recovered cut, a complete orbit, a real wall pick, ordinary
PNG pixels and session recovery in a second Python process. The reference
keeps the original camera and includes the limitations visible in that view.

### Remaining 0b work

The [181L publication comparison](performance/181l_publication_20261215.md)
includes the changed-cut and inverted-side controls. Keep the ordinary
images and both renderers as independent references.

1. **Applied frame and pose implemented.** The [camera control](../tests/test_camera_intent_revision.py)
   sends obsolete replies on both sides of a retry. [Studio](../molsysviewer/js/tests/e2e/studio-image-export.e2e.ts)
   changes frame and camera with a draw pending and checks the new frame,
   pose and pixels. The [registered software cases](performance/181l_interaction_20261215.md#software-checks-on-eight-cpus)
   passed on eight CPUs with their existing limits. The four-CPU
   [diagnostic trace](performance/181l_interaction_20261215.md#software-deadlines-on-four-cpus)
   locates the long wait during GPU readback on SwiftShader.
2. **Long jobs and shared capture checked on source and installed wheels.** Keep
   [invalid and misrouted reply controls](../tests/test_image_export_request.py),
   [deadline and ownership tests](../tests/test_movie_async_ownership.py)
   and [real Movie contention](../tests/_jupyter_png_movie.mjs). See the
   [live results](performance/181l_interaction_20261215.md#live-jupyter-capture)
   for progress, file protection and retry.
3. **Live source and installed recovery passed.** [The PNG scenario](../tests/_jupyter_png.mjs)
   uses two views, a detached panel and 30 cycles on one kernel.
   The [December 16 repeat](performance/hp35_hover_20261216.md#live-kernel-replay)
   matched the December 15 cameras and decoded controls. The
   [installed pair](performance/181l_installed_20261216.md#what-happened-in-the-notebook)
   matched both runs and passed four further notebook profiles.
4. **Performance in progress.** Replay [the new driver](../devtools/benchmarks/rendering_181l_review.py)
   for 181L. Keep [pointer, hit, marked draw and readback](performance/181l_interaction_20261215.md#wall-highlight)
   separate. [Two paired experiments](performance/181l_interaction_20261215.md#paired-polling-on-181l-and-tctim)
   measured idle and moving interaction on both 181L and TcTIM. Keep
   native polling at 30. The [TcTIM orbit](performance/181l_interaction_20261215.md#tctim-interface)
   missed 16.7 ms. [Both HP35 fixtures](performance/trajectory_scale_20261211.md#physical-gpu-follow-up-on-december-15)
   now have EGL draw, navigation, disposal and orbit measurements.
   [Repeated seeks](performance/trajectory_scale_20261211.md#revisiting-confirmed-frames)
   isolated the cost to the native state update on 104,856 atoms.
   [State timings at both sizes](performance/hp35_state_updates_20261215.md)
   place most elapsed time inside the first representation update.
   The same comparison exposed a capped peptide classified as a ligand.
   `45219683` preserves polymer identity and the size-dependent opening.
   [Studio layout](performance/hp35_state_updates_20261215.md#studio-layout-during-seeks)
   accounted for most of that delay. `c893ccce` avoids redundant counter
   writes. [Geometry and first mount](performance/hp35_studio_20261216.md)
   are measured separately. `6e7fc2a8` builds each chain once and
   `267ec82b` preserves the buttons through selection and context changes.
   [Both selection orders](performance/hp35_layout_20261216.md)
   exposed costly layout after count changes. The panel now fills the
   remaining height, confines paint to each chain and
   [indexes mounted groups](performance/hp35_layout_20261216.md#dispatch-and-the-group-index).
   [First selection](performance/hp35_native_20261216.md#first-selection)
   now starts pending marking links on the last dock resize.
   [Real pointer input after a seek](performance/hp35_hover_20261216.md)
   exposed stale residue targets and slow hit testing. `0e80e42e`
   resolves actions on the displayed frame and bounds hit testing
   by chain. [Repeated openings](performance/hp35_open_20261216.md)
   separate collection from repainting. `84c688db` reduces retained
   listeners and the median time to reopen the dock. In
   [three representations](performance/hp35_shading_20261216.md)
   the first shaded hover finalized the same overlay variant.
   `75e92e40` [prepares the overlay and releases old depth levels](performance/hp35_preparation_20261216.md)
   under the [Mol* integration rules](molstar_compatibility.md).
   [Canvas resize](performance/hp35_resize_20261216.md) now covers
   interrupted slides, fractional pixels and repeated openings with and
   without tracing. `b21cfe6c` prevents the inset from overshooting on
   early frames. Keep the ordinary replay as a control for slow starts.
   Physical presentation remains unmeasured.
   [Vertex writes](performance/hp35_native_20261216.md#writing-water-vertices)
   took the largest share of samples in `createLinkLines`. The batched
   writer is an isolated experiment. Nine line styles and
   [screen picks](performance/hp35_native_20261216.md#pixel-picks-after-a-frame-change)
   matched. The [unprofiled comparison on GPU 1](performance/water_lines_20261216.md)
   covered both HP35 and a solvated POPC membrane. Keep the shipping
   writer. The [TcTIM repeat](performance/tctim_cadence_20261216.md)
   separates browser cadence and GPU elapsed time and covers peak
   memory and 30 reopens. At 16.8–16.9 ms the ordinary p95 still
   missed 16.7 ms. [Matched driver caches](performance/tctim_hover_20261216.md)
   exposed two missing first hits. `4ea4c07b` keeps a delayed GPU
   result for an unchanged pick. [Cold picking after rotation](performance/tctim_pick_linking_20261216.md)
   is faster on parallel drivers with `20c095ed`. Linking during
   rotation caused stalls. Keep preparation tied to an actual pick.
   [Moving between chains](performance/tctim_pointer_20261216.md)
   exposed old hits under a new pointer position. The corrected build
   recovered both chains and the background without a second GPU read
   for the first change. [Separating the two shader waits](performance/tctim_marking_20261216.md)
   led to skipping inactive animation in static vertex programs.
   Cold first marks improved 71–75% in TcTIM. The
   [HP35 replay](performance/hp35_variants_20261216.md) checked first
   interaction, opening, memory and recovery. It isolated first use
   of animated programs and a later wait for unused variants.
   [Shared ownership](performance/shared_programs_20261216.md) now
   limits pending work to live programs. First use of an animated color
   program still blocks a synchronous draw. The [asynchronous control](performance/hp35_async_20261216.md)
   recovered the chosen state on interruption. Deferring compilation
   delayed paused picking or the first use of optional passes. Keep the
   current preparation. [181L from MSV read through first pick](performance/181l_open_20261216.md)
   now separates Python recovery and driver cache history for each camera.
   [First-use measurements](performance/181l_startup_20261216.md)
   led to [MolSysMT PR #765](https://git.uibcdf.org/MolI/molsysmt/pulls/765).
   The proposed factory moves the import cost to the first scientific
   request. The [first applied draw](performance/181l_draw_20261216.md)
   waited on cylinder color. Pausing the loop during replay delayed
   feedback and slowed reuse. Keep the loop running. The [depth
   comparison](performance/181l_depth_20261217.md) found a cold gain
   but delayed the first transparent draw after context recovery.
   Keep the current scheduler. [Both 181L orbits](performance/181l_orbit_20261217.md)
   retained every plane, image and wall click. The plain p95 ranged
   from 16.8 to 17.0 ms. The animation timeline reached 16.8 ms
   and measured GPU intervals reached 12.18 ms. The first cylinder
   location lookup accounted for over half the cold wait in each of
   picking and marking in the earlier unpaused traces. The
   [native control](performance/181l_clip_20261217.md) reproduced
   the cold wait at identical pixels. A specialized plane reduced
   time to first mark in 181L. The same pilot delayed a native
   change from plane to sphere. [One and two moving planes](performance/181l_sections_20261217.md)
   recovered the original cut and images. Specializing both counts
   delayed a mixed clip. Reusing the general ray intervals helped
   on the first pair in EGL but left the single-plane pick slow.
   Keep both pilots isolated. The [cylinder comparison](performance/181l_interior_20261217.md)
   supports the integrated interior, clip synchronization and near-plane
   changes. Cold time through the first wall mark fell from about 18.5
   to 14.2 s in the initial pairs. [Section timings](performance/181l_section_motion_20261217.md)
   now separate delivery, update, draw and GPU time. Reusing the
   editing discs brought plain p95 to 16.9–17.2 ms. [Section progress](performance/181l_clip_cost_20261217.md)
   reduced median input to first matching pass from 18.2 to 6.2 ms in
   the 60 Hz publication test. The [wait study](performance/181l_waits_20261217.md)
   found pending GPU work at all 18 long initial intervals. One later
   pause and the earlier ordinary inventory difference remain open.
   The target for applied p95 is still 16.7 ms.
   Keep the orbit target and the independent export measurement.
   The [memory measurements](performance/hp35_studio_20261216.md#memory-and-scale)
   suggest insufficient headroom for a million atoms. Reassess
   on a larger allocation and check physical presentation.
5. **Human review open.** Use the [opening gallery and paired exports](performance/181l_interaction_20261215.md#default-openings-and-a-matched-export),
   [visible Qt route](checkpoints.md#parallel-host-investigations) and
   [trial script and verified files](performance/181l_trials_20261216.md#run-the-two-observations-separately).
   Keep anonymized results and errors. Extend the matched tool comparisons
   where the applications are available.

**Phase 0 review.** Recheck late delivery, invalid output, endpoint closure,
concurrent views and successful retry. Require the ordinary figure and its
independent replay. Review the publication comparison and each item above
against the [host matrix](#acceptance-and-handoff). Record remaining gaps
and their next checks before starting phase 1. A single passing Qt or
browser run covers only that route.

**December 17 source review.** On `f7b6a3a1` the local source checks
covered late and misrouted replies, invalid PNG output, concurrent
views, endpoint closure, retries, Movie ownership, camera state, the
two 181L views and the [depth controls](performance/181l_depth_20261217.md).
207 tests passed. The live Qt and Jupyter runtime markers excluded
two cases. The restricted run of the first 188 tests timed out in
the Movie cross-loop pause check. A direct write to the asyncio wake
socket reproduced `PermissionError(1)`, as in the
[previous diagnosis](performance/hp35_hover_20261216.md#reproduction-and-validation).
Outside that restriction, the socket accepted the byte and both the
isolated check and extended selection passed at the original deadline.
Retain the following scope for [host acceptance](#acceptance-and-handoff).

| Surface | Evidence now available | Open check |
| --- | --- | --- |
| Python and saved figures | Source and [installed readers](performance/181l_installed_20261216.md#what-the-reader-proves) recovered all eight figures. Both installed strict checks detected different MolSysMT inputs. | Check historical files by series if available. The two native builds differ. |
| Browser and Studio | The [software checks](performance/181l_interaction_20261215.md#software-checks-on-eight-cpus) passed at eight CPUs. Four CPUs missed the Movie deadline. Both small EGL orbits missed 16.7 ms. [TcTIM](performance/tctim_hover_20261216.md#pointer-and-pixels) recovered the first hover with both cache histories. [181L depth and opacity](performance/181l_depth_20261217.md) matched the native image controls. [181L clocks](performance/181l_orbit_20261217.md) separate GPU time from confirmed draws. | Revisit the [residual delays](performance/181l_waits_20261217.md) if optimizing cuts. Measure presentation separately. Keep the four-CPU failure visible. |
| Jupyter and detached Studio | The [installed replay](performance/181l_installed_20261216.md#what-happened-in-the-notebook) covered 30 PNG retries, six stationary and eight moving saves, two popup steps, closing a view and two visible retries after hidden timeouts. | Repeat prolonged notebook retention separately from the 30 same-page TcTIM cycles when qualifying a candidate. |
| Visible Qt | Unavailable on this host. No active desktop on seat 0. | Run the [visible checks](standalone_supported_environment.md#ixtlilton-visible-window-review) on a physical display. |
| Human interpretation | Zero participants. The [automated rehearsal](performance/181l_trials_20261216.md) checks selection through the section disc and fresh MSV recovery. The publication compositor remains a benchmark. | Run the blind PNG reading and five independent Studio tasks. Record unavailable steps. |

**December 17 handoff.** On `29bdf547` the focused local selection passed
183 checks of request correlation, late and invalid PNGs, endpoint lifetime,
concurrent views, retry, Movie ownership, camera and 181L recovery. Two live
controls were excluded. The separate [source Jupyter run](development_data.md#december-17-progressive-lighting)
then passed all 30 cancellation and retry cycles, shared capture with Movie,
panel recovery and cleanup. Both 181L views remain independently readable.
The publication replay kept all nine output hashes in each of 12 launches.
The proposed draw target remains unmet.

The maintainer deferred checks that need a physical display on December 17.
Keep visible Qt, display latency and on-screen trials pending for a suitable
host. No human readings have been collected. The table above retains
the next checks for each surface. This review allows the phase 1 experiment
to proceed without certifying those hosts or a release.

Comparison panes, offline HTML and optional engine workflows still
require their own demonstrations in the relevant phases.

## 1. Progressive lighting for still images

Extend [PNG and figure export](../molsysviewer/exports.py) and the
[image renderer](../molsysviewer/js/src/managers/viewport-image-renderer.ts)
with the same explicit choice in Python and Studio. Keep ordinary PNG
defaults. Offer screen-space global illumination (SSGI) with bounded
iterations, denoising, progress and cancellation. Keep output scaling,
multisampling and illumination separate. Mol* 5.13.1 interprets
`maxIterations` as an exponent. Record actual iterations and path.

1. **Prove the path.** Adapt the [181L experiment](render_quality_vision.md#feasibility-check-on-181l)
   in the [browser replay](../molsysviewer/js/tests/e2e/surface-replay.probe.ts)
   using the [wall and fills](development_data.md#december-11-surface-and-comparison-replay).
   Wait for the requested draw and [image assets](../molsysviewer/js/src/plugin/image-assets.ts).
   Capture ordinary, four SSGI iterations, then ordinary again at 320 × 240.
   Reading `imagePass` again can reapply canvas settings. Inspect the actual
   pass at draw time on both ordinary and cancellable routes. Require the
   original pixels back on the pinned deterministic setup and unchanged
   frame and camera throughout.
   The [December 17 experiment](performance/181l_lighting_20261217.md)
   demonstrates both paths and the effect of adaptive tracing on pixels.
   Keep the method interception confined to measurement.
2. **Python option done.** Following the [API layering rule](engineering_rules.md#1-the-layering-rule-api-first),
   [image requests](../tests/test_image_export_request.py) accept an explicit
   illumination recipe. [The renderer confirms completed tracing](performance/181l_illumination_api_20261217.md).
   The ordinary request and PNG remain unchanged when omitted.
3. **Studio connected.** The [export panel](../molsysviewer/js/src/ui/panels/export-panel.ts)
   offers the same choice in the canvas and a detached panel.
   [Studio unit checks](../molsysviewer/js/tests/unit/studio-image-exports.test.ts)
   cover correlation, deadlines and missing confirmation.
   [Both browser paths](../molsysviewer/js/tests/e2e/studio-illumination.e2e.ts)
   passed cancellation, retry and [ordinary pixel recovery](performance/studio_illumination_20261218.md)
   with 181L and pentalanine.
4. **Automated print comparison complete.** The [physical GPU comparison](performance/181l_print_20261218.md)
   at 2400 × 1800 on light, dark and transparent backgrounds covers
   edges, text, cavity depth, time, memory and exact recovery. The
   [TcTIM comparison](performance/tctim_scalar_20261218.md) confirms
   all 68 assigned colours and the fixed 4–8 Å scale. Shading can hide
   small differences. Preserve the exact values and the ordinary control.
   Report unavailable modes explicitly.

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

### Implementation sequence for styles

1. **One reversible recipe tested.** The [181L colour trial](performance/181l_preset_20261218.md)
   uses [existing styles](../molsysviewer/styles.py). The
   [style tests](../tests/test_styles.py) cover apply, undo, redo,
   reopen and Python replay. Keep the explicit auto control and check
   the rendered cut during live changes as well as on session recovery.
2. **One Studio round trip tested.** The [181L comparison](performance/181l_studio_style_20261218.md)
   starts with a session without figure options. It checks the
   [style composer](../molsysviewer/js/src/ui/panels/style-composer.ts),
   [FigureSpec](../molsysviewer/figures.py), [session state](../molsysviewer/session.py)
   and both **Copy Python** actions. The [workbench checks](../tests/test_workbench_figure_state.py)
   recover the same scene. The Studio download still includes editing
   graphics and omits the overlay legend. Keep the benchmark composition
   distinct when designing publication panels.
3. **Two panels, then a plot.** The [181L pilot](performance/181l_panels_20261218.md)
   renders an overview and a detail with separate cameras. The existing
   [producer route](../molsysviewer/exports.py) preserves the sheet and
   its single source. A general layout in figure export is still pending.
   The [TcTIM comparison](performance/tctim_plot_20261218.md) uses
   [figure observations](../tests/test_figure_observations.py) and
   checks bounds alongside [Movie composition](../tests/test_movie_composition.py).
   Its [reader tests](../tests/test_tctim_plot.py) cover the 68 row
   mappings, linked scales, two sites beyond the threshold, deliberate
   omission, overflow and missing samples.
4. **Print and review.** Test the [output matrix](#professional-outputs).
   Verify physical size, raster resolution, vector text and crop with an
   independent reader. TcTIM has a 300 ppi PNG, SVG and PDF proof.
   The [181L checks](performance/181l_vector_20261218.md) cover vector
   labels and leaders, a recovered cut, alpha over two backgrounds
   and native 300 and 600 ppi sources. The [four-way gallery](performance/181l_gallery_20261218.md)
   now compares automatic, uniform, carbon and selective treatments
   at matched physical size. The [illustrative comparison](performance/181l_illustration_20261219.md)
   adds native fill and outlines with and without transparent objects.
   A separate leader clears HOH 230 while preserving the projection of
   Asp10 O. The [measured 1TCD comparison](performance/tctim_illustration_20261220.md)
   tests the fill and contours on a scientific scalar palette. The plot
   and key retain the exact values while the shaded colours differ.
   Collect human legibility and preference separately before recommending
   defaults.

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

The [synthetic TcTIM proof](performance/tctim_persistence_20261218.md)
separates four states, two denominators, the two possible outcomes of
evaluating frame 18 and a distance axis in nm. It exercises missing
coverage on fixed coordinates. Statistical uncertainty on a measured
ensemble remains open.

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

1. **Single frame packaged.** The [181L package](performance/181l_scene_package_20261220.md)
   recovers an ordered structure, three clip planes and the publication
   observation with a [standard-library reader](../devtools/benchmarks/portable_scene.py).
   [Tests](../tests/test_181l_scene_package.py) reject changed assets,
   ambiguous members and an inverted cut that claims the original observation.
2. **Wall transfer verified.** The [comparison](performance/181l_wall_transfer_20261220.md)
   matches the direct mesh and GLB in world Å. It maps nodes to the
   frozen owners and verifies both mouth planes separately from the
   structural section. The structural negative changes the native PNG
   with identical GLB bytes. An offline reader catches a missing plane.
3. **Editable project reopened.** The [181L experiment](performance/181l_blender_project_20261220.md)
   passed the [independent Blender process test](../tests/test_181l_blender_project.py).
   The relocated project recovered both projections, named source meshes,
   materials and the scoped cuts. Built-in drivers select the inverted
   structural half while the two baked mouth cuts stay fixed. Original
   meshes and the frozen metadata remain in the project.
4. **A second editable project reopened.** [Measured TcTIM](performance/tctim_blender_20261220.md)
   transfers the visible native cartoon, 68 individually editable
   scalar sites and the exact linked vector plot. Its embedded data
   carries all 103 contacts and the original scientific frame.
5. **A newly saved structural scene reaches Cycles.** The
   [development command](development_data.md#december-22-frozen-structural-still-and-installed-hosts)
   accepts an MSV selected by the user. It builds its own editable
   Blender project from the Mol* geometry, keeps the saved perspective
   camera and bakes active structural section planes. The project carries
   the original atom selection as metadata. The supported subset is
   structural meshes, spheres and cylinders on one paused canvas.
   Studio dispatch now accepts the generated project and its matching MSV.
   It verifies the source structure, applies the current perspective camera
   and rejects a changed structure or section. Studio can also prepare and
   render the live scene on CPU. The corresponding Movie workflow prepares
   projects from the authored timeline and renders the resulting ZIP from
   Studio or Python. The [1.0 qualification scope](pre_1_0_expansion_work_plan.md#candidate-scope-and-qualification)
   covers those structural routes. General scientific overlays and selection
   highlighting in Blender have their own transfer requirements.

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

1. **CPU worker lifecycle verified.** The [181L still](performance/181l_cycles_cpu_20261220.md)
   ran twice in real Blender. The [worker tests](../tests/test_cycles_cpu_worker.py)
   exercise an absent executable, a failed render, timeout, invalid
   output, cancellation during sampling and a successful retry.
2. **Independent 181L comparison verified.** The [CPU figure](performance/181l_cycles_figure_20261220.md)
   uses [figure export](../molsysviewer/exports.py) to bind the original
   producer pixels, frozen science, label layer and session. The
   [OptiX still](performance/181l_cycles_optix_20261220.md) verifies the
   physical device and compares the same camera, silhouette, alpha
   and label positions.
3. **Studio receives completed 181L stills.** The [receiving control](performance/181l_studio_cycles_20261220.md)
   shows a real CPU result and the archived OptiX still in **Studio → Export**.
   Moving the live camera during the CPU render preserved the new
   pose and the result's frozen camera.
4. **Studio dispatches a prepared scene.** The [181L control](performance/181l_studio_cycles_dispatch_20261220.md)
   checks the session, geometry and project identity, then passes the
   frozen live perspective camera to Blender. It covers a real CPU render,
   cancellation that retains the prior result and refusal after a scene
   edit.
5. **Native Jupyter dispatch verified.** The [kernel check](performance/181l_jupyter_cycles_20261220.md)
   used the same full camera for CPU and a selected RTX 2080 Ti. A
   second CPU request was cancelled, and an unavailable OptiX UUID
   preserved the prior PNG and receipt.
6. **TcTIM dispatch verified.** [Measured 1TCD](performance/tctim_blender_20261220.md)
   repeats the CPU and OptiX routes in native Jupyter with the same
   prepared measurements, camera and scale. Qualify visible Qt separately.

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

Author the animation in Movie with the interactive Mol* canvas. When
the timeline is ready, select Cycles for the final image sequence or
video. A script can also pair MolSysMT coordinates and results with
Blender geometry, cameras and animation. Movie provides the shared
sampling, scientific annotations and encoding workflow for scripts
and Studio users.

1. **Sample first.** Add a renderer-independent list of expected times,
   structures and observations to the [Movie story](../tests/test_movie_story.py).
   Compare the evaluated states before launching any worker.
2. **Render and resume.** Feed the phase 4 worker one sample, then the
   sequence below. Extend [export tests](../tests/test_movie_export.py) for
   one corrupt frame, an interrupted job and a changed recipe. Record which
   frames were reused and why.
3. **Encode and inspect.** Compare decoded frames with the sequence and
   the [browser story](../molsysviewer/js/tests/e2e/movie-story.e2e.ts).
   Repeat through the [Movie panel](../molsysviewer/js/src/ui/panels/movie-panel.ts).

The [first 181L control](performance/181l_cycles_movie_20261220.md)
covers steps 1–3 for a single prepared molecular frame and six camera
poses. It recovered the saved Movie, verified each pose against a
separate orbit calculation, resumed after interruption and regenerated
a corrupt PNG. An uninterrupted run reproduced the frames and video.
The [HED control](performance/hed_cycles_movie_20261220.md) transfers
changing structures and scientific overlays from six checked Mol* draws.
Its resumed and uninterrupted renders match. It uses a fixed Cycles light
rig for this prepared scene. The [native Movie panel](performance/hed_cycles_movie_20261220.md#studio-and-python)
selects the verified CPU sequence on demand and keeps render work resumable.
The [24 fps source benchmark](performance/hed_cycles_motion_20261220.md)
preserves the full sampled timeline and quantifies variation in a short
denoising comparison. The [Movie panel and Python](performance/hed_cycles_motion_20261220.md#studio-and-python-at-24-fps)
receive the same films in native Jupyter. The
[animated lighting control](performance/hed_cycles_lighting_20261220.md)
binds evaluated intensities to the prepared frames. Broader scene support
still requires receiving controls.

The [linked-preview checkpoint](performance/hed_cycles_preview_and_webgpu_20261220.md)
adds HED surface and material changes, independent Blender ownership
checks, a real failing encoder and the Mol* route with Blender absent.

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

The [first notebook pane](performance/hed_cycles_preview_and_webgpu_20261220.md#linked-preview-in-jupyter)
uses exact prepared Movie samples. Native Jupyter checks newest-result
delivery, 30 pane closes and reopening the saved Movie. The checkpoint
compares matched cold and reused Blender processes. The [live 181L pane](performance/181l_linked_cycles_and_offscreen_20261221.md#linked-stills-in-a-real-notebook)
adds camera and structural-section updates, independent panes and transport
reconnect. The [approved preview control](performance/181l_approved_cycles_and_publication_gpu_20261221.md)
adds detached publication rendering, TcTIM with two sections and the
same-canvas physical navigation comparison. Continue with visible Qt and
broader prepared-scene admission.

1. **Request identity.** Trace the [Movie endpoint](../molsysviewer/viewer/_movie_endpoint.py)
   and [preview clock](../molsysviewer/js/src/managers/movie-preview-clock.ts).
   Add a reverse-order delivery case to the [seek workflow](../molsysviewer/js/tests/e2e/movie-seek.e2e.ts)
   that reuses a pose at a different sample time.
2. **Reconnect.** Extend [popup fidelity](../tests/test_popup_snapshot_fidelity.py)
   with an older in-flight result. Exercise real disconnects in the notebook,
   then repeat in visible Qt. Record the last accepted revision per pane.
3. **Choose the worker lifetime.** Compare cold and warm processes on the
   same sequence. Include service time, time waiting in the queue, navigation
   p95 and retained resources after idle expiry.

Offer an opt-in linked draft preview alongside the phase 4 comparison.
During rotation, picking or scrubbing, keep the interactive Mol* canvas
in charge. After a short measured pause, send a low-resolution request
and progressively refine the latest result.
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

The [181L checkpoint](performance/hed_cycles_preview_and_webgpu_20261220.md#physical-vulkan-and-webgl2)
compares native WebGPU on Vulkan, Chrome on physical WebGL2 and a
world-space CPU pick oracle. Native device recreation reproduces the
draw. The [physical Chrome run](performance/181l_linked_cycles_and_offscreen_20261221.md#webgpu-from-chrome-on-a-physical-device)
preserves both HP35 scales with Dawn compatibility. The
[neutral 181L comparison](performance/181l_linked_cycles_and_offscreen_20261221.md#common-offscreen-still)
measures quality and cold timings across three engines. The
[full native scene and publication-scale repeats](performance/181l_approved_cycles_and_publication_gpu_20261221.md)
extend those controls. The [isolated Mol* 6 comparison](performance/native_molstar_and_approved_figures_20261221.md)
exercises live molecular representations, atomic picking and automatic
fallback. The [follow-up](performance/rendering_followup_20261221.md)
isolates opaque-surface framing, checks native model and frame changes,
and reproduces the compatibility shader failures. The
[provider experiment](performance/publication_pilot_20261221.md#mol-webgpu-compatibility)
restores the 181L pick, clipped image and automatic fallback using the
physical compatibility adapter. The [Ixtlilton trial](development_data.md#december-21-visible-vulkan-on-ixtlilton)
qualifies visible presentation on a core Vulkan adapter. Require the
maintained provider to pass both compatibility and visible checks before
assessing adoption.

1. **Establish parity.** Reuse the [181L reader](../devtools/benchmarks/rendering_181l.py)
   and [wall picks](../molsysviewer/js/tests/e2e/surface-replay.probe.ts)
   for an isolated adapter. Record a real draw, the selected device and
   the first unsupported feature on each host.
2. **Exercise scale and failure.** Pair the [scale inputs](../tests/test_representative_scale_benchmark.py)
   with the [trajectory probe](../molsysviewer/js/tests/perf/trajectory-window-probe.ts).
   Keep [WebGL status checks](../molsysviewer/js/tests/unit/webgl-status-overlay.test.ts)
   as a UI control. Require separate device loss and recovery evidence
   from the new adapter.
3. **Decide per task.** Report interactive results separately from the
   native still comparison below. Keep an unsuccessful prototype isolated
   and record the reason to retain the current renderer.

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

**Proposed engineering targets for evaluation.** The [first 181L results](performance/rendering_181l_20261215.md#results)
cover application draws on the reference GPU. Visible highlighting and
presentation remain open. The targets carry no release claim.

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

1. **New contributor.** Follow the [first-day instructions](rendering_first_task.md#first-day)
   and recover the ordinary figure. Compare the unchanged control and the
   [new publication view](rendering_first_task.md#implementation-steps) in
   separate output directories.
2. **Figure review.** Compare the [Python and Studio publication proofs](performance/publication_api_20261221.md#181l-anchors-and-tctim-at-178-mm)
   for 181L and TcTIM. Print both TcTIM layouts at 178 mm and use the result
   to decide the preset. Continue from the prepared
   [pentalanine recipe](performance/publication_pilot_20261221.md#pentalanine-scene-reuse)
   when adding a new editable conformer case.
3. **Compatibility and visible presentation.** Reuse the isolated Mol*
   experiment to evaluate a maintained candidate with both shader controls
   and wider primitive, representation and clipping coverage. Repeat the
   [Ixtlilton physical GPU control](development_data.md#december-21-visible-vulkan-on-ixtlilton)
   on that maintained candidate.
   Repeat the real Jupyter kernel on the installed artifacts at
   qualification and keep the [deferred 0b checks](#remaining-0b-work).

4. **Larger Movie scenes.** Start from the
   [tiled HP35 control](development_data.md#december-21-sectioned-movie-at-104856-atoms).
   The [installed Jupyter replay](development_data.md#december-21-installed-hp35-movie-in-jupyter)
   checks playback, recovery and PNG capture against the frozen coordinates.
   The [installed System comparison](development_data.md#december-21-system-chains-mounted-on-demand)
   checks the first draw and the first visible chains independently.
   The installed wheel also receives keyboard navigation, late annotations
   and the full Movie replay.
   The [separate video and Blender runs](development_data.md#december-21-hp35-mp4-and-cycles)
   check 14 decoded frames and a three-sample transfer to Cycles.
   The [complete Cycles replay](development_data.md#december-21-complete-hp35-cycles-movie)
   receives the whole timeline from the recovered MSV, checks both the
   section position and normal, and reproduces the 14 PNGs and MP4
   after cancellation and single-frame repair.

For each contribution, record the revision, scene, command, host and result.
Link the evidence, state any unresolved decision and name the next test.
Update the [delivery table](#delivery-order) and [current checkpoint](checkpoints.md#resume-development)
when the next task changes.
