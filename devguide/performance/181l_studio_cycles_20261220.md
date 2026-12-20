# Receiving a completed Cycles still in Studio

**Studio received the frozen 181L still.** The development control
opened the original 181L session in Chromium and started a real
Cycles CPU render in Blender 4.5.17. The live Mol* perspective
moved from `[32, -5, 60]` Å to `[57, 19, 53]` Å while the
CPU job was active. **Studio → Export → Cycles still** showed
the result from the publication camera. The live camera retained
the new pose.
[Capture, receipt and replay](../development_data.md#december-20-cycles-still-in-studio)

The same view then received the previously qualified OptiX PNG.
Studio showed the actual RTX 2080 Ti device, 800 × 600 dimensions,
the publication camera and 181L source frame 0. Both displayed
camera transforms matched their producer receipts. The browser
received and downloaded the original PNG bytes. Dismissing the
still preserved the live camera, and the preview stayed out of
the scene replay and saved state.
[CPU and OptiX comparison](181l_cycles_optix_20261220.md)

## Python and rendering separation

On a displayed view, `view.export.show_cycles_still(filename,
observation=receipt)` checks the completed PNG and its Cycles
receipt before sending the transient preview. Studio keeps one
still, with the captured camera and source next to the image.
The user can download the PNG or dismiss it while the Mol* canvas
stays available for interaction.

The Chromium proof uses the production Studio and Python view
with the repository's adapted notebook transport. It covers
completion and display for CPU and OptiX files. The receiving job
took 28.794 s. The focused Python run had 117 passing tests and three
unselected host checks. All 539 JavaScript unit tests and the TypeScript
check passed. The [follow-up](181l_studio_cycles_dispatch_20261220.md)
covers starting and cancelling a render from Studio. General live scene
preparation, native Jupyter and visible Qt remain open. Keep Movie
authoring in Mol*. The [video plan](../pre_1_0_rendering_work_plan.md#5-animations-and-video-through-movie)
uses the same distinction between interactive authoring and
explicit final rendering.
