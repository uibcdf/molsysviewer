# VISION: High-Fidelity Rendering and Blender Integration

**Approved for pre-1.0 planning on December 15, 2026.** The
[work plan](pre_1_0_rendering_work_plan.md) starts with reliable capture
and covers seven feature phases through interactive Blender preview and
WebGPU evaluation. This page retains the evidence and design options.

## Feasibility check on 181L

On December 15, 2026, a local experiment used MolSysViewer
[`32a30bef`](https://git.uibcdf.org/MolI/molsysviewer/commit/32a30bef6c83d5ff710813b2e50f063bcea67f43),
the [saved 181L wall](development_data.md#december-11-surface-and-comparison-replay)
and the installed Mol* 5.13.1 in Chromium 159 with SwiftShader. The
[fixture](../molsysviewer/js/tests/e2e/surface-replay-fixture.py) verifies
the input digest. The experiment used the native renderer directly.
Blender and hardware GPU validation remain open. The experiment used
no new public API.

**Still images.** Mol* already offers [screen-space global illumination](https://molstar.org/illumination/)
in WebGL. Its [image pass](https://github.com/molstar/molstar/blob/v5.13.1/src/mol-canvas3d/passes/image.ts#L120)
selects progressive illumination when enabled and supported, otherwise
it takes the ordinary render path. After the first draw and
[image asset readiness](../molsysviewer/js/src/plugin/image-assets.ts),
the test checked the saved camera before and after each 320 × 240
capture. Switching from multisampling at level 2 to four illumination
iterations changed 14,087 pixels by more than three levels in at least
one RGB channel. Switching back reproduced the original PNG byte for
byte. This establishes a reversible change. Image quality, print sizes,
hardware cost and temporal stability still need evaluation.

The [December 17 PNG experiment](performance/181l_lighting_20261217.md)
extended this check to all four archived 181L views on SwiftShader
and EGL. A repeated read of the screenshot pass resets illumination.
Mol* also adjusts ray steps with elapsed time. The controlled schedule
reproduced the lit pixels on each renderer across both PNG routes.
Four iterations still showed visible grain. The Python option, Studio
control and print-size review remain open.

**Blender handoff.** The [native GLB exporter](https://github.com/molstar/molstar/blob/v5.13.1/src/extensions/geo-export/glb-exporter.ts)
produced 13 meshes, two materials, no camera, no named nodes and no
channel tag. A positive-Z clipping plane through the lining centroid
changed ten structural render objects and the PNG. The GLB remained
byte-identical (11,672,748 bytes). The test changed the structural
clip alone, without adding handles or a disc. A mesh-only handoff
can therefore conceal an exposed pocket.

The [shared scene description](pre_1_0_rendering_work_plan.md#one-scientific-scene)
and the [image export direction](image_export_direction.md) explain how
the plan addresses these limits.

## A single workflow for exploration and rendering

MolSysViewer should remain responsive while a scientist moves the camera,
selects atoms and follows a trajectory. Start from the existing Mol* canvas
and offer publication and illustrative styles, readable labels and explicit
lighting choices. Reserve cinematic depth of field, glass, complex materials
and motion blur for compositions that can tolerate them. Verify that a style
change preserves scientific meaning.

### Optional Blender integration

The [proposed workflow](pre_1_0_rendering_work_plan.md#what-the-scientist-sees)
puts the controls in MolSysViewer. Export a portable scene without Blender.
With Blender configured, use a local background process for editable
projects, Cycles stills and Movie frames. Display the result next to Mol*
and refine a linked preview when navigation pauses. Keep the live
selection and source state in MolSysViewer. MolecularNodes remains an
independent option to evaluate for molecular editing in the exported copy.

### GPU evaluation

Compare WebGL and WebGPU for interactive rendering. Measure a native
offscreen candidate against Cycles for full-scene lighting. Identify
the actual method, device and host in each run. The
[performance and visual review](pre_1_0_rendering_work_plan.md#speed-and-visual-quality)
tracks motion, response to selection, time to a usable image, resource
cost and the reader's ability to interpret the science.

### Delivery

Use the [delivery order](pre_1_0_rendering_work_plan.md#delivery-order)
for the reliable capture work followed by seven feature phases.
The [Movie timeline](movie_timeline_design.md) owns sampling and playback.

