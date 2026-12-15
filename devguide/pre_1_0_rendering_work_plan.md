# MolSysViewer rendering work plan before 1.0

**Approved planning scope, December 15, 2026.** All seven phases belong
in pre-1.0 development. The first deliverable is a reproducible comparison
of saved images. The final demonstration takes one molecular scene from
interactive inspection to a figure, an editable Blender file, a rendered
Movie and an interactive notebook preview. It also compares a working
WebGPU prototype with the current renderer on the same hardware.

The [181L feasibility check](render_quality_vision.md#feasibility-check-on-181l)
is the starting evidence. All seven deliveries are open. No tag, public
API signature, change of default renderer or new release gate is implied.
Review the supported surfaces of each delivery against the
[scope expansion plan](pre_1_0_expansion_work_plan.md) and the
[candidate checklist](checkpoints.md#candidate-acceptance-checklist).
Keep the existing acceptance work for [Movie #34](https://git.uibcdf.org/MolI/molsysviewer/issues/34),
[moving capture #35](https://git.uibcdf.org/MolI/molsysviewer/issues/35) and
[Mol* #39](https://git.uibcdf.org/MolI/molsysviewer/issues/39) independently
traceable.

## Delivery order

| Phase | Deliverable | Depends on | First acceptance case |
| --- | --- | --- | --- |
| 1 | Optional progressive lighting for Mol* stills | Current PNG export | Restore the original 181L image after a lit capture |
| 2 | Publication and illustration styles | 1 | Reopen a TcTIM figure and recover its visual and scientific settings |
| 3 | Editable Blender scene | Shared scene description below | Reopen the 181L cutaway in Blender with both mouths intact |
| 4 | Blender Cycles stills | 2, 3 | Render the same framing on CPU and a physical GPU |
| 5 | Blender Movie export | 4 and the existing Movie evaluator | Decode a timed ligand sequence and verify each sampled state |
| 6 | Interactive Blender preview in Jupyter | 4 and the frame identity checks from 5 | Scrub, cancel, reconnect and close without a stale frame or a surviving worker |
| 7 | WebGPU and native GPU rendering | Reference images from 1–2 and timing controls from 5 | Render and pick a real scene, compare quality and cost, and recover from device loss |

Start with phases 1 and 2. Phase 3 can start once the first reference
scene is frozen. Check WebGPU adapter availability and select hardware
early. Keep the WebGL and Blender work runnable independently of WebGPU.

## One scientific scene

MolSysViewer owns the [scene](scene_contracts.md), [session](session_reproducibility.md),
[figure specification](../molsysviewer/figures.py) and [Movie timeline](movie_timeline_design.md).
Scientific providers own their results. At a completed draw or an explicit
Movie sample, freeze one versioned description for the chosen renderer.
Derive it from the existing owners. A renderer must never recalculate a
pocket, complete a missing observation or change trajectory membership.

| Record | Information to preserve |
| --- | --- |
| Source and time | Source identifiers and digests, local and original structure indices, scene revision, and exact sample time when applicable |
| Objects | Stable identities, owners, tags, atom and group mappings, layer membership, visibility, coordinates with units, instances and geometry |
| Composition | Camera projection, position, target, up, field of view or orthographic scale, aspect, framing, structure sections, per-shape clips and their retained sides |
| Appearance | Resolved colours and colour space, opacity, material and lighting parameters, scalar ranges, background and alpha convention |
| Overlays | World anchors, text, legends, plots, screen layout and [producer observations](figure_observation_contract.md) |
| Output | Requested and actual renderer, version, device, quality settings, dimensions, input hashes, declared conversions and output digest |

Resolve capabilities before writing. List unsupported objects or effects
by identity. Require an explicit user choice for an approximation or an
omission and record it. Preserve the original scene, camera, playhead,
selection and destination on failure or cancellation. A saved session must
still open without Blender or a GPU. Keep older figure and Movie recipes
readable with their original defaults.

## 1. Progressive lighting for still images

Extend [PNG and figure export](../molsysviewer/exports.py) through the
[existing image renderer](../molsysviewer/js/src/managers/viewport-image-renderer.ts).
Expose the same explicit choice in Python and Studio. Keep today's PNG
behaviour as the default. Offer screen-space global illumination (SSGI)
with bounded iterations and denoising. Report the actual rendering path.
Mol* 5.13.1 selects either progressive illumination or its ordinary image
pass. Keep multisampling, output scale and SSGI iteration counts distinct.

1. Turn the [181L experiment](render_quality_vision.md#feasibility-check-on-181l)
   into an opt-in browser check. Use the [verified wall and fill inputs](development_data.md#december-11-surface-and-comparison-replay).
   Wait for the requested draw and [image assets](../molsysviewer/js/src/plugin/image-assets.ts).
   Verify the source frame and camera before and after each capture.
2. Capture the ordinary image, four SSGI iterations and the ordinary image
   again at 320 × 240. Inspect the executed iterations and decoded pixels.
   Require exact restoration on the pinned deterministic setup. The observed
   pixel difference is a diagnostic, never a quality threshold.
3. Repeat at 2400 × 1800 on a physical GPU with light, dark and transparent
   backgrounds. Check edge halos, text, colour scales and visibility inside
   the cavity. Exercise unsupported hardware, excessive dimensions, timeout,
   cancellation and another successful export in the same view.

**Exit.** A user can request and reproduce the chosen path in Python and
Studio. Ordinary captures survive every outcome. Retain side-by-side images
and a human assessment at publication size.

## 2. Reusable publication and illustration styles

Keep [appearance separate from structural recipes](scene_look_styles_direction.md).
Start with a publication style for readable figures and an illustrative
style with flat shading and clear silhouettes. Compare subtle outlines,
ambient occlusion, shadows, antialiasing and sharpening on identical views.
Add material roughness and metallic response where supported. Keep depth
of field and other effects that obscure measurements opt-in.

Record the resolved settings in the figure recipe and round-trip them
through a session, **Copy Python** and batch variants. Support print sizing
by converting physical dimensions and 300 or 600 dpi to explicit pixel
dimensions. Check device limits before rendering. Keep palette values,
colour bars, labels and scientific annotations legible at the intended size.

**Exit.** Reopen the [TcTIM interface figure](../tests/test_tctim_figure_evidence.py)
in a fresh process. Recover the same named observation, camera and style.
Verify that style changes leave the atom mapping and measured values
unchanged. Review 181L and TcTIM at final size against the original PNGs.

## 3. Editable Blender scene

Build a one-frame exporter and a versioned Blender import script. Compare
the native Mol* GLB meshes plus an explicit object mapping with direct
geometry transfer. Evaluate [MolecularNodes](https://bradyajohnston.github.io/MolecularNodes/)
for editable molecular representations. Retain provider geometry for
surfaces and overlays. Record the axis, origin and length conversion,
including any recentering by the mesh exporter. Construct named collections,
cameras and materials, then save a self-contained `.blend` file.

Translate structure sections and local mouth planes independently. Test
both a clipped and an unclipped scene. Bake cuts into geometry or reconstruct
them as editable operations. Exclude manipulation handles. Declare which
labels are geometry and which overlays require a separate composition pass.

**Exit.** Open the file in a fresh Blender process without the source
checkout. Verify the camera, all 53 lining atom identities, both mouth
planes, the Asp10 O anchor and the retained side of the structural cut.
Invert the cut and verify a visible change while the mouths remain fixed.
The original GLB carried identical bytes across this change. Keep that
case as a negative control.

## 4. Still images with Blender Cycles

Run [Cycles](https://www.cycles-renderer.org/features/) in an isolated
local Blender process. Start with a CPU reference and add explicit GPU
selection. Extend the existing Python and Studio export workflow with
device, samples, seed, denoising, lighting, colour management and transparent
film settings. Record the device that performed the render. Distinguish a
missing executable, incompatible version, unavailable device, worker failure
and invalid output. Keep ordinary Mol* exports independent of Blender.

**Exit.** Produce a publication PNG and its reproducibility record from
both the live scene and a reopened session. Compare the 181L and TcTIM
anchors, silhouettes, scale and visibility on CPU and physical GPU. Check
the requested alpha channel and overlay layout. Interrupt the worker during
rendering, keep the previous file intact and complete a subsequent export.

## 5. Animations and video through Movie

Send each [evaluated Movie sample](../molsysviewer/viewer/movie.py) to
the Blender worker through the [existing export lifecycle](../molsysviewer/viewer/_movie_export.py).
Drive camera, structure, appearance, lighting,
visibility and annotations at each exact sample time. Reuse geometry only
while its source and topology remain valid. Keep the frame queue bounded.
Render a PNG sequence with its manifest first, then use the existing MP4
and WebM encoders. Keep offline HTML playback on its existing runtime.

**Exit.** Use the [three-second lysozyme and HED control](../tests/_movie_story.py).
At 2 fps verify all six samples at 0, 500, 1000, 1500, 2000 and 2500 ms.
Check the structure sequence `0, 0, 0, 1, 2, 0`. Keep the synthetic controls
labelled and distinguish evaluated absence at 1500 ms from an unevaluated
interaction at 2000 ms. Check the source frame of every label and plot.
Decode the video and check frame order, duration and overlays.
Repeat at 24 fps with 72 frames to review flicker, denoising and motion.
Test reverse seeks, cancellation, encoder failure and the original Movie
export without Blender. Motion blur must never invent intermediate
scientific states.

## 6. Interactive Blender preview in Jupyter

Add an opt-in preview to the live widget. Keep Mol* responsive for
navigation and picking. Send a low-resolution request after a settled
camera change or Movie seek, then refine the latest result. Identify each
request by view, scene revision, camera and sample time. Bound work to one
active render and the newest pending request per preview. Drop obsolete
replies. Show progress, the displayed frame and a cancel action.

**Exit.** In a real Jupyter kernel, rotate 181L, change its cut, scrub the
Movie forwards and backwards, then deliver an older result last. Confirm
only the newest result is shown. Close and reopen a popup, stop the worker,
reconnect and recover the saved session. Confirm independent views still
work. Repeat 30 open and close cycles on one kernel. Record latency to
first and refined images, memory after cleanup and zero orphan processes.
Use the [existing Jupyter checks](../tests/test_jupyter_live_capture.py)
as controls. Keep preview optional for ordinary notebook recovery.

## 7. WebGPU and native GPU rendering

Build an isolated WebGPU prototype using an explicitly identified Mol*
provider or a separate test renderer. Keep the locked WebGL build as the
control. Check the actual adapter and capabilities in Chromium, Jupyter
and the visible Qt host. A browser exposing `navigator.gpu` alone cannot
establish support. Keep any Mol* upgrade under its own review.

First render and pick 181L. Implement progressive lighting and compare
depth, clipping and transparency with phase 1. Then exercise coordinate
updates and buffer reuse on the [104,856-atom trajectory](performance/trajectory_scale_20261211.md).
Compare with a native offscreen renderer on the same still if a separate
engine offers a measurable capability. Evaluate OSPRay or OptiX against
the Cycles reference before adding a new dependency. Record which route
uses rasterization, screen-space lighting or full-scene ray tracing.

**Exit.** Demonstrate the prototype on physical hardware. Match camera,
atom picks, frame indices, clipping and overlay anchors. Exercise a missing
adapter, device loss and recovery through the existing WebGL route with
an explicit status. Compare first draw, median and p95 frame times, peak
memory and export cost at equal resolution and quality. Record cold and
warm runs separately. Recommend adoption only for demonstrated benefits
with scientific parity. A measured decision to retain WebGL is valid.
Missing hardware leaves the comparison open.

## Acceptance and handoff

Use 181L for the final walkthrough. Reopen the saved wall, cut the
protein, export the same view through Mol* and Cycles, and inspect the
editable file. Animate a camera move around the static structure in Movie.
Pause the notebook preview on a chosen sample and match that sample
against the decoded video. Pick Asp10 O in WebGL and WebGPU and verify
the same source atom. Keep the moving ligand test as a separate check of
structure changes.

MolSysViewer owns implementation and the evidence for each phase. Use
Linux and Python 3.14 for the initial local checks. Record the MolSysViewer
revision, actual dependency versions, renderer, GPU and driver, inputs,
commands, settings and output checksums. Retain reusable inputs and evidence
under the [shared data policy](development_data.md). Remove disposable
workers, caches and frame sequences after their final use.

- **Scientific review.** Require exact identity, membership, visibility
  and sample time. Compare projected landmarks at the same resolution,
  starting with a one-pixel tolerance for geometric anchors. Record any
  justified adjustment before comparing engines. Review text placement,
  cavity exposure and palette readability separately from pixel metrics.
- **Integration review.** Follow the [optional engine rules](../MOLSYSSUITE_GUIDE.md#optional-engines-and-external-methods)
  and [dependency inventory](dependency_contract.md). Verify the selected
  executable and native version. Test both an ordinary installation without
  Blender and a designated installation that must execute it. Keep worker
  scripts under project control and treat scene data as data.
- **Delivery review.** For each phase retain the runnable test, a small
  Python example, the Studio or notebook workflow where applicable, a
  before/after comparison and the supported-host matrix. Record software
  rendering, physical GPU results and visible Qt review separately. Review
  remaining gaps with the maintainer before advertising support.

## Start here

Extend the [181L browser replay](../molsysviewer/js/tests/e2e/surface-replay.probe.ts)
with the phase 1 capture sequence. Pair it with
[image request checks](../tests/test_image_export_request.py) and the
[Studio PNG workflow](../molsysviewer/js/tests/e2e/studio-image-export.e2e.ts).
Review the first images and the failure behaviour before fixing names
for the Python options or adding a new default style.
